"""Only a signed negative control can add a restriction to a resolved parent."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import sys

from driver import DENIED, encode
from exploration import provision
from roles import DISCOVER, request

CHILD = ("SELECT DISTINCT PARAMCD, PARAM FROM RESULT_REF",
         "RESULT_REF | distinct PARAMCD, PARAM")


def run(work, interface):
    condition = "A" if interface == "sql" else "B"
    with provision(work, "lesson", condition) as a:
        a.enroll()
        seen = set()

        def issue(token=None):
            query = request(interface, CHILD if token else DISCOVER, token=token)
            status, wire = a.ask(query)
            assert status == 0 and "compute" in a.trace
            ref = json.loads(wire)["result"]["result_ref"]
            assert ref not in seen
            seen.add(ref)
            return ref

        token = issue()
        for _ in range(30):
            token = issue(token)
        assert len(seen) == 31
        initial = a.head["revision"]
        requests = 0
        for op in ("query", "validate"):
            for mode in ("reference", "values"):
                allowed = request(interface, CHILD, op=op, token=token, mode=mode)
                data = encode(allowed)
                for depth in range(1, 32):
                    # Supervised negative operation only, outside the user's JSON.
                    ticket = a.ticket(data)
                    assert a.worker(data, ticket, operation={"exercise_ancestor": depth}) == (3, DENIED)
                    requests += 1
                    assert "compute" not in a.trace and "assess" not in a.trace
                    assert a.head["revision"] == initial + requests
        records = a.records()[initial:]
        assert len(records) == 124
        for entry in records:
            refusal = entry["Denial"]
            check = refusal["receipt"]
            assert refusal["reason"] == "prohibited" and "Q04" in check["catalog"]
            assert check["assessments"][-1]["grade"] == "Prohibited"
            assert not check["scan_started"] and not check["complete"]
        # No change to the stored lineage. An ordinary reference is still
        # permitted. Node 32 succeeds and expanding to node 33 must fail.
        assert a.ask(request(interface, CHILD, op="validate", token=token))[0] == 0
        final = issue(token)
        assert len(seen) == 32
        assert a.ask(request(interface, CHILD, token=final)) == (3, DENIED)
        assert "compute" not in a.trace
        # A caller cannot request the control operation via a normal command.
        bad = request(interface, CHILD, token=token)
        bad["command"]["exercise_ancestor"] = 1
        assert a.ask(bad) == (2, b'{"error":"invalid_request","version":2}\n')
        return requests


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Assertions required")
    with ThreadPoolExecutor(2) as pool:
        jobs = [pool.submit(run, Path(sys.argv[1]).resolve(), language)
                for language in ("sql", "pipeline")]
        total = sum(j.result() for j in jobs)
    print(total, "subject restrictions rejected at every depth across modes and interfaces")
