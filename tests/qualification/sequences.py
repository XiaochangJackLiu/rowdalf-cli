"""History, paired transcripts and common corruptions, using public controls only."""
import argparse
import concurrent.futures
from pathlib import Path
import time

from compare import configure, exact, pipeline, request
from driver import Audience, DENIED, encode
from fixtures import oracle


def mutations(expected):
    # The two front ends can be wrong in exactly the same way. Test the
    # independent wire check after simulating that common error.
    from compare import expected_bytes
    want = expected["pilot.routine.ALT"]
    _, wire = expected_bytes(want)
    exact((0, wire), want)
    corrupt = [
        (0, wire[:-1]),
        (0, b" " + wire),
        (0, b'{"version":2,' + wire[1:]),
        (0, b'{"extra":null,' + wire[1:]),
        (0, wire + wire),
        (0, wire.replace(b"Week 2", b"Week 3")),
        (3, wire),
        (0, DENIED),
    ]
    for pair in corrupt:
        try:
            exact(pair, want)
        except (AssertionError, ValueError):
            continue
        raise AssertionError("same corruption survived independent wire check")
    return len(corrupt)


def history(work, suffix, cases, expected, prefix, sequence, interface):
    template = cases[prefix + ".ALT"]
    transcript, times = [], []
    with Audience(work, template["fixture"], suffix) as study:
        configure(study, template["context"])
        study.enroll()
        raw = (cases[prefix + ".ALT"]["request"] if interface == "sql"
               else pipeline(prefix + ".ALT"))
        validate = dict(raw, command=dict(raw["command"], op="validate"))
        data = encode(validate)
        ticket = study.ticket(data)
        first = study.worker(data, ticket)
        assert "assess" not in study.trace
        if prefix == "pilot.routine":
            assert first == (0, b'{"result":{"compute":"permitted","kind":"validation",'
                             b'"structure":"valid","terminology":["unverified"]},"version":2}\n')
        else:
            assert first == (3, DENIED) and "compute" not in study.trace
        transcript.append(first)
        for step in sequence:
            if step == "restart":
                # Every call already starts a new process. Drop the prior
                # connection and all in-memory timers too. Preserve only
                # durable state and the signed deployment.
                head = study.head
                study.deadlines.clear()
                study.connect()
                assert study.head == head
                retry = study.worker(data, ticket)
                assert retry == (3, DENIED) and "compute" not in study.trace
                assert study.head["revision"] == head["revision"] + 1
                transcript.append(retry)
                continue
            name = prefix + "." + step
            _, evidence, elapsed = request(study, name, cases[name], interface)
            exact(evidence[:2], expected[name])
            transcript.append(evidence[:2])
            times.append(round(elapsed, 3))
        # A malformed public operation and a deliberate fresh question
        # after a refusal exercise the later effects of both histories.
        malformed = study.ask('{"version":2}')
        assert malformed == (2, b'{"error":"invalid_request","version":2}\n')
        transcript.append(malformed)
        final = study.ask(raw)
        exact(final, expected[prefix + ".ALT"])
        transcript.append(final)
        records = study.records()
        assert len(records) == study.head["revision"]
        assert "Enroll" in records[0] and "Denial" in records[-(3 if final[0] == 0 else 2)]
        if prefix != "pilot.routine":
            assert all("Denial" in r and not r["Denial"]["receipt"]["scan_started"] for r in records[1:])
        return transcript, times


def run(work, suffix="json", workers=3):
    book = oracle("requests")
    expected = oracle("expected", "--suite", "pilot")
    corruptions = mutations(expected)
    jobs = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
        for i, sequence in enumerate(book["sequences"]):
            for group in ["routine", *book["pairs"]]:
                for side in ([""] if group == "routine" else [".A", ".B"]):
                    for interface in ("sql", "pipeline"):
                        key = i, group, side, interface
                        jobs[key] = pool.submit(history, work, suffix, book["cases"], expected,
                                                "pilot." + group + side, sequence, interface)
        streams = {k: job.result() for k, job in jobs.items()}
    times = {}
    count = 0
    for (i, group, side, interface), (transcript, samples) in streams.items():
        baseline = streams[(i, group, ".A" if side else "", "sql")][0]
        assert transcript == baseline, (i, group, side, interface)
        times[f"{i}.{group}{side}.{interface}"] = samples
        count += len(transcript)
    (work / f"history-{suffix}.json").write_text(encode(times))
    print(suffix, len(streams), "histories,", count, "requests,", corruptions,
          "common wire corruptions caught", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("formats", nargs="*")
    parser.add_argument("--workers", type=int, default=3)
    args = parser.parse_args()
    for suffix in args.formats or ["json"]:
        run(args.work.resolve(), suffix, args.workers)
