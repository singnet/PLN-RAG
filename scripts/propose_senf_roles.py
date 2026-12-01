"""Draft one SENF role mapping from development passages and their accepted atoms."""
import argparse
import json
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import get_settings
from core.lm import create_lm
from core.senf.proposals import propose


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
