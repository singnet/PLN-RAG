"""Seal source-grounded scoring before joining anonymous codes to the arms."""
from common import *
def main():
    root=D/'fresh'
    verify('fresh/seal.json')
    assert not (root/'judgments-seal.json').exists()
    corpus=rd(root/'inventory.json')
    n=len(corpus)*3
    assert len(list((root/'captures').glob('*/*/complete.json')))==n
    for folder in ['audit-input','audited','link-input','final-links']:
        assert len(list((root/folder).glob('*.json')))==n,folder
    names=['fresh/seal.json','grade-instructions.txt','link-instructions.txt']
    for folder in ['audit-input','audited','link-input','final-links']:
        names += [str(p.relative_to(D)) for p in sorted((root/folder).glob('*.json'))]
    for k in ('adjudicate.py','extra_review.py','spellings.py','adjudicate_links.py','fresh/review-notes.md'):
        if (D/k).exists():names.append(k)
    save(root/'judgments-seal.json', dict(utc=now(),files={k:sha(D/k) for k in names}))
if __name__=='__main__':main()
