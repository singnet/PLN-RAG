"""Durable, document-disjoint expansion of exact predicate role signatures."""
import fcntl
import hashlib
import json
import os
import re
import sqlite3
import subprocess
import sys
import tempfile
import uuid
from collections import defaultdict
from contextlib import closing
from itertools import combinations
from pathlib import Path

from core.lm import create_lm
from core.senf.extractor import _ROLE_REGISTRY
from core.senf.proposals import propose
from core.senf.role_evaluation import ReadRoles, read_roles
from core.senf.role_registry import RoleRegistry, load_registry
from core.senf.types import SENF_PAYLOAD_KEY
from core.statement_validation import parse_expression

ROOT = Path(__file__).resolve().parents[2]
DEV_DOCUMENTS = 3
HELDOUT_DOCUMENTS = 2


def sha(data):
    return hashlib.sha256(data).hexdigest()


def text_id(text):
    return sha(" ".join(text.casefold().split()).encode())


def positional_examples(batches):
    """Use only accepted top-level predicates with a matching stored positional frame."""
    by_signature = defaultdict(list)
    for passage, atoms, metadata in batches:
        frames = metadata.get(SENF_PAYLOAD_KEY, {}).get("frames", [])
        positional = {(f["source_atom_id"], f["predicate_head"], len(f["roles"])) for f in frames
                      if f["roles"] and all(r["name"] == f"Arg{i}" for i, r in enumerate(f["roles"]))}
        for atom in atoms:
            _, label, body, *_ = parse_expression(atom)
            if not isinstance(body, list) or not body or not isinstance(body[0], str):
                continue
            key = (body[0], len(body) - 1)
            if ((label, *key) in positional and key not in _ROLE_REGISTRY
                    and re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", key[0])):
                by_signature[key].append({"passage": passage, "atom": atom})
    return by_signature


def stress25(cfg, root, candidate, parent):
    output = root / ("stress25-" + uuid.uuid4().hex)
    argv = [sys.executable, str(ROOT / "scripts/check_senf_expansion_stress25.py"),
            "--candidate", str(candidate), "--tape", cfg.senf_stress25_tape,
            "--tape-sha256", cfg.senf_stress25_tape_sha256, "--output", str(output)]
    if parent:
        argv.extend(["--baseline", str(parent)])
    with (root / (output.name + ".log")).open("w") as log:
        process = subprocess.run(argv, stdout=log, stderr=subprocess.STDOUT,
                                 env={**os.environ, "SENF_ROLE_EXPANSION_ENABLED": "false"})
    path = output / "decision.json"
    receipt = json.loads(path.read_text()) if path.exists() else {}
    result = receipt.get("decision", "inconclusive")
    if result == "pass":
        reports = receipt["reports"]
        if (process.returncode != 0 or reports["candidate"]["registry_sha256"] != sha(candidate.read_bytes())
                or reports["baseline"]["registry_sha256"] != (sha(parent.read_bytes()) if parent else None)):
            raise ValueError("Stress25 receipt does not identify the tested registries")
    return {"decision": result, "path": str(path.relative_to(root)), "reason": receipt.get("reason")}


class RoleExpansion:
    def __init__(self, cfg):
        self.cfg = cfg
        self.root = Path(cfg.senf_role_expansion_dir).resolve()
        self.root.mkdir(parents=True, exist_ok=True)
        self.db = self.root / "decisions.sqlite3"
        self.base = None
        if cfg.senf_role_registry_path:
            self.base = self.snapshot(Path(cfg.senf_role_registry_path).read_bytes())
        base_hash = self.base.stem if self.base else ""
        with closing(sqlite3.connect(self.db)) as db, db:
            db.execute("CREATE TABLE IF NOT EXISTS seed (id INTEGER PRIMARY KEY, digest TEXT NOT NULL)")
            db.execute("INSERT OR IGNORE INTO seed VALUES (1, ?)", (base_hash,))
            if db.execute("SELECT digest FROM seed WHERE id=1").fetchone()[0] != base_hash:
                raise ValueError("Expansion directory belongs to a different starting role registry")
            db.execute("CREATE TABLE IF NOT EXISTS candidates (signature TEXT PRIMARY KEY, record TEXT NOT NULL)")
            db.execute("CREATE TABLE IF NOT EXISTS versions (digest TEXT UNIQUE NOT NULL)")

    def snapshot(self, data):
        path = self.root / (sha(data) + ".json")
        if not path.exists():
            with tempfile.NamedTemporaryFile(dir=self.root) as temp:
                temp.write(data)
                temp.flush()
                os.fsync(temp.fileno())
                try:
                    os.link(temp.name, path)
                except FileExistsError:
                    pass
        if path.read_bytes() != data:
            raise ValueError("Registry snapshot differs from its content address")
        return path

    def versions(self):
        with closing(sqlite3.connect(self.db)) as db:
            return [(v, self.root / (v + ".json")) for v, in db.execute("SELECT digest FROM versions ORDER BY rowid")]

    def observe(self, text, source, batches):
        groups = positional_examples(batches)
        if not groups:
            return
        content = text_id(text)
        doc_id = source.document_id if source else content
        origin = source.kind if source else "unspecified"
        # Serialize proposal, gate and activation across service processes sharing this directory.
        # Other workers can read the last committed registry while a benchmark is running.
        with (self.root / "worker.lock").open("a") as lock, closing(sqlite3.connect(self.db)) as db:
            fcntl.flock(lock, fcntl.LOCK_EX)
            for (predicate, arity), examples in groups.items():
                signature = f"{predicate}/{arity}"
                row = db.execute("SELECT record FROM candidates WHERE signature=?", (signature,)).fetchone()
                state = json.loads(row[0]) if row else {
                    "predicate": predicate, "arity": arity, "status": "pending", "documents": [], "judgments": {}}
                if state["status"] in ("activated", "withheld"):
                    continue
                docs = state["documents"]
                seen = {text_id(e["passage"]) for d in docs for e in d["examples"]}
                distinct = [e for e in examples if text_id(e["passage"]) not in seen]
                if distinct and all(d["id"] != doc_id and d["content"] != content for d in docs):
                    docs.append({"id": doc_id, "content": content, "kind": origin, "examples": distinct})
                self.save(db, signature, state)
                try:
                    self.advance(db, signature, state)
                except Exception as exc:
                    # Persist partial work and retry infrastructure failures on the next observation.
                    state.update(status="pending", reason=f"Evaluation unavailable ({type(exc).__name__})")
                    self.save(db, signature, state)

    @staticmethod
    def save(db, signature, state):
        with db:
            db.execute("INSERT OR REPLACE INTO candidates VALUES (?,?)", (signature, json.dumps(state)))

    def advance(self, db, signature, state):
        docs = state["documents"]
        if len(docs) < DEV_DOCUMENTS:
            state["reason"] = f"Waiting for {DEV_DOCUMENTS} distinct proposal documents"
            self.save(db, signature, state)
            return
        versions = self.versions()
        parent = versions[-1][1] if versions else self.base
        if state.get("abstained"):
            return
        if "draft" not in state:
            evidence = {"predicate": state["predicate"], "arity": state["arity"],
                        "examples": [dict(source_id=d["id"], **e) for d in docs[:DEV_DOCUMENTS] for e in d["examples"]]}
            data = json.dumps(evidence, ensure_ascii=False).encode()
            draft, reason = propose(data, create_lm(), parent)
            state["proposal_reason"] = reason
            if draft is None:
                state.update(reason="Proposer abstained on frozen development evidence", abstained=True)
                self.save(db, signature, state)
                return
            state["draft"] = self.snapshot(draft.model_dump_json(exclude_none=True, indent=2).encode()).name
            self.save(db, signature, state)
        draft, _ = load_registry(self.root / state["draft"])
        entry = draft.entries[-1]
        for doc in docs[DEV_DOCUMENTS:]:
            if doc["id"] not in state["judgments"]:
                lm = create_lm()
                state["judgments"][doc["id"]] = [read_roles(entry, e, lm) for e in doc["examples"]]
                state["judge_model"] = lm.model
                state["judge_instructions_sha256"] = sha(ReadRoles.instructions.encode())
                self.save(db, signature, state)
        judgments = [r for rows in state["judgments"].values() for r in rows]
        results = [r["outcome"] for r in judgments]
        distinguished = {tuple(pair) for r in judgments for pair in r["distinguishable_swaps"]}
        required = set(combinations([role.name for role in entry.roles], 2))
        if "unsupported" in results:
            state.update(status="withheld", reason="Held-out source contradicts the proposed mapping")
        elif "unresolved" in results or not required.issubset(distinguished) or sum(d["kind"] != "synthetic" for d in docs[DEV_DOCUMENTS:]) < HELDOUT_DOCUMENTS:
            state.update(reason="Need resolved roles on two distinct non-synthetic held-out documents and all controls")
        else:
            # Another signature may have activated while this one awaited documents.
            baseline = load_registry(parent)[0].entries if parent else []
            parent_hash = parent.stem if parent else None
            combined = RoleRegistry(version=1, entries=[*baseline, entry],
                                    proposal=draft.proposal.model_copy(update={"base_registry_sha256": parent_hash}))
            combined.extend(_ROLE_REGISTRY)
            candidate = self.snapshot(combined.model_dump_json(exclude_none=True, indent=2).encode())
            state["candidate"] = candidate.name
            state["stress25"] = stress25(self.cfg, self.root, candidate, parent)
            decision = state["stress25"]["decision"]
            if decision == "pass":
                state.update(status="activated", reason="Held-out roles supported and Stress25 passed")
                with db:
                    db.execute("INSERT INTO versions VALUES (?)", (candidate.stem,))
                    db.execute("UPDATE candidates SET record=? WHERE signature=?", (json.dumps(state), signature))
                return
            state.update(status="withheld" if decision == "regression" else "pending", reason=f"Stress25 {decision}")
        self.save(db, signature, state)
