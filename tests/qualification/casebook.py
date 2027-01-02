"""Generate and pin fresh synthetic ADLB cases outside the participant environment.

There is no import path, caller-provided seed, study file, schedule or release grant.
Only the four queryable members can enter the worker's build-time allowlist.
"""
import hashlib
import json
from pathlib import Path
import secrets
import subprocess
import sys

from fixtures import FIXTURES, ROOT

ORACLE = ROOT / "tests/query_oracle/visit_reference.py"
MEMBERS = (("trial1", "trial1_twin"), ("trial2", "trial2_twin"))
LATER = ("later1", "later2")
REFERENCE_FILES = (ORACLE, ORACLE.with_name("reference.py"), Path(__file__).with_name("decisions.py"))


def require(ok):
    if not ok:
        raise ValueError("invalid comparison binding")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def reference_revision():
    return sha(b"".join(hashlib.sha256(p.read_bytes()).digest() for p in REFERENCE_FILES))


def generate(inputs, private):
    """Only the installer calls this on freshly created output directories."""
    rng = secrets.SystemRandom()
    body = json.loads((FIXTURES / "query/adlb.json").read_bytes())
    known = rng.choice([("ALT", "Alanine"), ("AST", "Aspartate")])
    extra = rng.choice([("ALP", "Alkaline Phosphatase"), ("LDH", "Lactate Dehydrogenase"),
                        ("BILI", "Bilirubin"), ("GGT", "Gamma Glutamyl Transferase")])
    tests = [known, extra, ("0" + str(rng.randrange(10, 99)), "Panel marker"),
             ("Q" + secrets.token_hex(3).upper(), "Exploratory assay")]
    rng.shuffle(tests)
    early = rng.sample(range(1, 10), 4)
    late = rng.sample(range(10, 25), 4)
    shift = rng.randrange(1, 4)
    offset = rng.randrange(1, 4)
    paths = []

    def save(folder, name, rows):
        rng.shuffle(rows)
        member = folder / name
        member.mkdir(mode=0o700)
        target = member / "adlb.json"
        with target.open("x") as fp:
            json.dump(dict(body, records=len(rows), rows=rows), fp, separators=(",", ":"))
        return target

    for i, replicas in enumerate(MEMBERS):
        visits = [(code, label, "Week " + str(n), n)
                  for j, (code, label) in enumerate(tests)
                  for n in (early[(j + i * shift) % 4], late[(j + i * offset) % 4])]
        # One optional visit occurs for a subset of tests only.
        visits.extend((*tests[j], "Follow-up", 30) for j in (i, i + 2))
        for r, variant in enumerate(replicas):
            # Repeated visits and contributor support are checked independently.
            prefix = f"S{i}{r}-"
            rows = [[prefix + str(person), *entry, None if r else float(rng.randrange(10, 91))]
                    for entry in visits for person in range(3 + r)]
            rows.extend(rng.sample(rows, k=2 + r))
            paths.append(save(inputs, variant, rows))
        # The next cut is for the trusted R runner only. No query worker can
        # admit it. It includes incomplete fields, ties and an empty optional test.
        omit = next(code for code, _ in tests if code.startswith("Q"))
        later = [["N", *v, None] for v in visits if v[0] != omit]
        later.extend([["N", known[0], known[1], "New visit", 31 + i, None],
                      ["N", "NEW", "Additional assay", "Tie B", 3, None],
                      ["N", "NEW", "Additional assay", "Tie A", 3, None],
                      ["N", "NEW", "Additional assay", "Tie B", 3, None],
                      ["N", "SKIP", "Incomplete assay", None, 1, None],
                      ["N", "SKIP", "Incomplete assay", "", 1, None],
                      ["N", "SKIP", "Incomplete assay", "No position", None, None],
                      ["N", None, "No code", "No code", 2, None],
                      ["N", "", "No code", "No code", 3, None]])
        save(private, LATER[i], later)
    return paths


def reference(inputs, private):
    """Independently decode and check six exact deliveries in an isolated process."""
    payload = []
    for names, later in zip(MEMBERS, LATER, strict=True):
        group = [(inputs / name / "adlb.json") for name in names] + [private / later / "adlb.json"]
        require(all(p.is_file() and p.resolve(strict=True) == p and p.stat().st_size <= 65536 for p in group))
        payload.append([p.read_bytes().decode() for p in group])
    result = subprocess.run([sys.executable, "-IB", ORACLE], input=json.dumps(payload).encode(),
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=10)
    require(result.returncode == 0 and not result.stderr and 0 < len(result.stdout) <= 65536)
    return result.stdout


def seal(inputs, private):
    result = reference(inputs, private)
    with (private / "clinical-key.json").open("xb") as fp:
        fp.write(result)
    return dict(version=1, reference=reference_revision(), key=sha(result),
                later={name: sha((private / name / "adlb.json").read_bytes()) for name in LATER})
