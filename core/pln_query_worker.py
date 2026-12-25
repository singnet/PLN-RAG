"""Run PeTTaChainer proof searches in a bounded child process.

PeTTaChainer answers every query in a fresh spawned process that compiles the
whole knowledge base again, so the service process never queries its own copy.
Upstream also sets an 8 GB Prolog stack limit, which lets one runaway proof
search take all of a small host's memory.

This module keeps the same spawn-per-query model but:
- loads the knowledge base in batches whose compile results are discarded.
  Upstream adds every statement in one `superpose` and returns the results;
  a rule compiles to thousands of variants, and printing them back took
  several GB for a 5,500-statement base, so every query process died;
- lowers the Prolog stack limit in the child, so a runaway search fails with a
  resource error instead of growing until the kernel steps in;
- marks the child as the first process for the OOM killer, so if memory still
  runs out the query dies and the service keeps running.
"""

import multiprocessing as mp
import traceback
from typing import List

from pettachainer.pln_validator import check_query


LOAD_BATCH = 200


def _bounded_worker(stack_limit: int, atoms: List[str], kb: str, steps: int, atom: str, conn) -> None:
    try:
        try:
            with open("/proc/self/oom_score_adj", "w") as f:
                f.write("1000")
        except OSError:
            pass
        # PeTTa reads DEFAULT_STACK_LIMIT when it first starts Prolog, which in
        # this fresh process happens in the PeTTaChainer() call below.
        import petta
        from pettachainer.pettachainer import PeTTaChainer

        petta.DEFAULT_STACK_LIMIT = stack_limit
        handler = PeTTaChainer()
        handler.kb = kb
        for i in range(0, len(atoms), LOAD_BATCH):
            adds = " ".join(f"(compileadd {kb} {a})" for a in atoms[i : i + LOAD_BATCH])
            handler.handler.process_metta_string(f"!(let $_ (superpose ({adds})) ())")
        result = handler.handler.process_metta_string(f"!(query {steps} {kb} {atom})")
        conn.send(("ok", result))
    except Exception as exc:
        conn.send(("err", (exc.__class__.__name__, str(exc), traceback.format_exc())))
    finally:
        conn.close()


def run_query(handler, atoms: List[str], query: str, steps: int, timeout_sec: float, stack_limit: int) -> List[str]:
    """Evaluate and validate `query` with `handler`, then prove it over `atoms` in a child process."""
    evaluated = handler._evaluate(query)
    handler._validate("query", query, evaluated, check_query)

    ctx = mp.get_context("spawn")
    parent_conn, child_conn = ctx.Pipe(duplex=False)
    worker = ctx.Process(
        target=_bounded_worker,
        args=(stack_limit, atoms, handler.kb, steps, evaluated, child_conn),
        daemon=True,
    )
    worker.start()
    child_conn.close()
    try:
        # Read before joining: a child with an answer larger than the pipe
        # buffer only exits once the answer has been read.
        if not parent_conn.poll(timeout_sec if timeout_sec and timeout_sec > 0 else None):
            raise TimeoutError(f"PeTTa query timed out after {timeout_sec} seconds")
        try:
            status, payload = parent_conn.recv()
        except EOFError:
            worker.join()
            raise RuntimeError(f"PeTTa query worker exited without a result (exit code {worker.exitcode})") from None
        if status == "ok":
            return [payload] if isinstance(payload, str) else payload
        err_type, err_msg, _tb = payload
        raise RuntimeError(f"PeTTa query worker failed [{err_type}]: {err_msg}")
    finally:
        parent_conn.close()
        worker.terminate()
        worker.join()
