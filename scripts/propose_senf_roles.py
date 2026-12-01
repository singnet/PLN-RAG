"""Draft one SENF role mapping from development passages and their accepted atoms."""
import argparse
import hashlib
import json
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import dspy
from pydantic import Field, model_validator

from config import get_settings
from core.lm import create_lm
from core.senf.extractor import _ROLE_REGISTRY
from core.senf.role_registry import ProposalOrigin, RoleEntry, RoleRegistry, StrictModel, Symbol, Text, load_registry
from core.statement_validation import is_valid_statement, parse_expression


class Example(StrictModel):
    source_id: Text
    passage: Text
    atom: Text


class Evidence(StrictModel):
    predicate: Symbol
    arity: int = Field(ge=1)
    examples: list[Example] = Field(min_length=1)

    @model_validator(mode="after")
    def check_signature(self):
        if (self.predicate, self.arity) in _ROLE_REGISTRY:
            raise ValueError(f"{self.predicate}/{self.arity} already has an inherited mapping.")
        for example in self.examples:
            valid, reason = is_valid_statement(example.atom)
            if not valid:
                raise ValueError(f"Invalid accepted atom in {example.source_id}: {reason}")
            term = parse_expression(example.atom)[2]
            if term[0] != self.predicate or len(term) - 1 != self.arity:
                raise ValueError(f"Signature mismatch in {example.source_id}")
        return self


class ProposeRoles(dspy.Signature):
    """Infer one reusable role mapping from the provided passages and accepted atoms.
    Use the argument order in the atoms, including in passive clauses. Describe what
    each filler denotes at the specificity the evidence supports. Give concise semantic
    role names and definitions and state applicability limits. A positional label alone
    adds no meaning. Do not add facts, repair missing information, or assume a narrower
    owner, unit or population. If the evidence is insufficient or contradictory about
    argument order, return a null entry and explain the ambiguity."""
    evidence: str = dspy.InputField(desc="Development evidence in JSON")
    reason: str = dspy.OutputField(desc="Brief source-grounded basis or reason to abstain")
    entry: RoleEntry | None = dspy.OutputField(desc="Exact predicate, arity, ordered roles and limits, or null")


def propose(evidence_bytes, lm, base_path=None):
    evidence = Evidence.model_validate_json(evidence_bytes)
    entries = []
    base_hash = None
    if base_path:
        base, base_hash = load_registry(Path(base_path))
        existing = base.extend(_ROLE_REGISTRY)
        if (evidence.predicate, evidence.arity) in existing:
            raise ValueError(f"{evidence.predicate}/{evidence.arity} already has a configured mapping.")
        entries = base.entries
    predictor = dspy.Predict(ProposeRoles)
    predictor.set_lm(lm)
    result = predictor(evidence=evidence.model_dump_json())
    if result.entry is None:
        return None, result.reason
    entry = RoleEntry.model_validate(result.entry)
    if (entry.predicate, entry.arity) != (evidence.predicate, evidence.arity):
        raise ValueError("Model proposed a different signature.")
    origin = ProposalOrigin(
        model=lm.model,
        evidence_sha256=hashlib.sha256(evidence_bytes).hexdigest(),
        instructions_sha256=hashlib.sha256(ProposeRoles.instructions.encode()).hexdigest(),
        reason=result.reason,
        base_registry_sha256=base_hash,
    )
    return RoleRegistry(version=1, entries=[*entries, entry], proposal=origin), result.reason


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence", type=Path)
    parser.add_argument("output", type=Path, help="new draft file, never installed automatically")
    args = parser.parse_args()
    if args.output.exists():
        parser.error(f"Output already exists: {args.output}")
    draft, reason = propose(args.evidence.read_bytes(), create_lm(), get_settings().senf_role_registry_path)
    if draft is None:
        print(f"Abstained: {reason}", file=sys.stderr)
        return 2
    # Publish a complete draft without replacing another concurrent proposal.
    with tempfile.NamedTemporaryFile(dir=args.output.parent, mode="w", encoding="utf-8") as tmp:
        tmp.write(draft.model_dump_json(indent=2, exclude_none=True) + "\n")
        tmp.flush()
        os.link(tmp.name, args.output)
    print(json.dumps({"draft": str(args.output), "model": draft.proposal.model}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
