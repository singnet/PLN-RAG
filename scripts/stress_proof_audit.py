"""Blind review packets for Stress25. Arm metadata stays in a separate index."""
import argparse
import ast
import hashlib
import json
from pathlib import Path


def digest(packet):
    return hashlib.sha256(json.dumps(packet, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def packet(question, sources, proofs):
    return dict(question=question, sources=sources, proofs=proofs)


def build(directory, captures):
    packets, index = {}, []
    for capture in captures:
        doc = json.loads(capture.read_text())
        for rows in doc['parsers'].values():
            for row in rows:
                q = row['end_to_end']['query']
                proofs = ast.literal_eval(q['proof']) if isinstance(q['proof'], str) else q['proof']
                item = packet(row['case']['question'], row['case']['texts'], proofs)
                key = digest(item)
                packets[key] = item
                index.append(dict(id=row['case']['case_id'], arm=capture.parent.name, key=key,
                                  repository_grade=row['answer_correct']))
    # Sorting by digest removes arm and case ordering.
    (directory / 'packets.json').write_text(json.dumps(dict(sorted(packets.items())), indent=2))
    (directory / 'index.json').write_text(json.dumps(index, indent=2))


def score(directory, labels):
    packets = json.loads((directory / 'packets.json').read_text())
    rows = json.loads((directory / 'index.json').read_text())
    for row in rows:
        key = row['key']
        item = packets[key]
        assert digest(item) == key
        if not item['proofs']:
            label = dict(support='abstained', reason='No proof.')
        else:
            label = labels.get(key, dict(support='unreviewed', reason='No exact blind judgment.'))
            if label['support'] == 'full' and not (label.get('passage') and
                    any(label['passage'] in source for source in item['sources'])):
                raise ValueError(f'Positive judgment requires a verbatim source passage: {key}')
        row.update(label)
    (directory / 'scored.json').write_text(json.dumps(rows, indent=2))


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('directory', type=Path)
    cli.add_argument('captures', nargs='*', type=Path)
    cli.add_argument('--labels', type=Path)
    args = cli.parse_args()
    if args.captures:
        args.directory.mkdir(parents=True, exist_ok=True)
        build(args.directory, args.captures)
    if args.labels:
        score(args.directory, json.loads(args.labels.read_text()))
