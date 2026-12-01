"""Apply the frozen scorer as paired captures become available."""
import hashlib
import time
from concurrent.futures import ThreadPoolExecutor
from score import D, read, sha, evaluator, judge


if __name__ == "__main__":
    for name, digest in read(D / "seal.json")["hashes"].items():
        assert sha(D / name) == digest
    pending = {t["pmid"]:t for t in read(D / "inventory.json")}
    tasks = []
    deadline = time.monotonic() + 2700
    with ThreadPoolExecutor(max_workers=4) as pool:
        while pending:
            if time.monotonic() > deadline:
                raise TimeoutError(list(pending))
            for p in list(pending):
                arms = ("baseline", "candidate")
                if not all((D / "fresh" / a / p / "complete.json").exists() for a in arms):
                    continue
                t = pending.pop(p)
                flip = int(hashlib.sha256(("scope-blind/" + p).encode()).hexdigest(), 16) % 2
                tasks.extend(pool.submit(judge, (t, a, "xy"[i ^ flip])) for i,a in enumerate(arms))
            if pending:
                time.sleep(5)
        result = [t.result() for t in tasks]
    evaluator.save(D / "judgments.json", result)
