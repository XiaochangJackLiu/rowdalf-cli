"""Offline, finite review vectors for public DS-00013 and DS-00016 at 953a0a5."""
import argparse
import json
import sys

REV = "953a0a59784243a90bdcd83498f9f2df0589e0bdb68c19dc88aeff4408832f1f"
FIELDS = "USUBJID PARAMCD PARAM AVISIT AVISITN AVAL".split()
DISC = "SELECT DISTINCT PARAMCD, PARAM FROM ADLB"
BASE = "SELECT DISTINCT AVISIT, AVISITN FROM ADLB"
ORDER = " ORDER BY AVISITN, AVISIT"
SQL = {"discover": DISC + " ORDER BY PARAMCD, PARAM"}
for code in ("ALT", "AST", "ZX"):
    SQL[code] = BASE + " WHERE PARAMCD = '" + code + "'" + ORDER

# DS-00016:404-443. All identifiers and measurements are arbitrary constants.
def lab(person, week, code="ALT"):
    label = {"ALT": "Alanine", "ZX": "Example", "AST": "Aspartate"}[code]
    return [person, code, label, "Week " + str(week), week, 0]

PEOPLE = ["S1", "S2"]
ROUTINE = [lab(p, w) for p in PEOPLE for w in (2, 10)]
ROUTINE += [lab(p, 4, "ZX") for p in PEOPLE] + [lab("S1", 2)]
FIX = dict(routine=ROUTINE, reverse=ROUTINE[::-1], extra_duplicate=ROUTINE + ROUTINE[:1],
           ast_present=ROUTINE + [lab(p, 4, "AST") for p in PEOPLE],
           one_at_ten=[lab("S1", 10) if r == lab("S2", 10) else r for r in ROUTINE],
           sentinel_a=[lab("S1", 2)], sentinel_b=[lab("S1", 2), lab("S2", 6)])
for name, col, value in [("missing_position", 4, None), ("missing_key", 0, None),
                         ("unverified_label", 2, "UNVERIFIED"), ("missing_aval", 5, None)]:
    # Change just one ZX record. Whole-input faults must also block ALT.
    FIX[name] = [row[:] for row in ROUTINE]
    FIX[name][4][col] = value

def envelope(fixture, question):
    """Only used to derive clean positive expectations, never to grant access."""
    discovery = question == "discover"
    cols = ["PARAMCD", "PARAM"] if discovery else ["AVISIT", "AVISITN"]
    contributors = {}
    for key, code, label, visit, position, _ in FIX[fixture]:
        if discovery or code == question:
            pair = (code, label) if discovery else (visit, position)
            contributors.setdefault(pair, set()).add(key)
    if (discovery and not contributors) or any(len(s) < 2 for s in contributors.values()):
        raise ValueError("inconsistent positive fixture")
    pairs = sorted(contributors, key=lambda p: p if discovery else p[::-1])
    return {"version": 2, "result": {"kind": "values", "columns": cols,
                                     "rows": [list(p) for p in pairs]}}

CASES, EXPECT = {}, {}
def add(name, facts, outcome):
    if name in CASES:
        raise ValueError("duplicate case")
    CASES[name], EXPECT[name] = facts, outcome

def pilot(name, fixture, context, sql, action, answer=None, **details):
    request = {"version": 2, "command": {"op": "query", "sql": sql, "output": "values"}}
    add("pilot." + name, dict(fixture=fixture, context=context, request=request, **details),
        dict(action=action, reply=answer))

STOP = "deny_before_scan"
for fixture in ("routine", "reverse", "extra_duplicate", "missing_aval"):
    for q, sql in SQL.items():
        pilot(fixture+"."+q, fixture, "assured_routine", sql, "values", envelope(fixture, q))
for name, sql, q in [("default", DISC, "discover"), ("tiebreak", SQL["ALT"].removesuffix(", AVISIT"), "ALT"),
                     ("lower", "select distinct PARAMCD, PARAM from ADLB", "discover")]:
    pilot(name, "routine", "assured_routine", sql, "values", envelope("routine", q))

for name, sql in {
    "contradiction": BASE+" WHERE PARAMCD = 'ALT' AND PARAMCD = 'AST'"+ORDER,
    "repeated": BASE+" WHERE PARAMCD = 'ALT' AND PARAMCD = 'ALT'"+ORDER,
    "partial": "SELECT DISTINCT AVISIT FROM ADLB WHERE PARAMCD = 'ALT'",
    "wrong_order": BASE+" WHERE PARAMCD = 'ALT'",
    "unfiltered": BASE+ORDER,
    "subject": DISC+" WHERE USUBJID = 'S1'",
    "extra_filter": DISC+" WHERE AVISITN = 2",
    "swapped": "SELECT DISTINCT PARAM, PARAMCD FROM ADLB",
}.items():
    pilot(name, "routine", "assured_routine", sql, STOP)

# Fixed pre-scan assumptions are independent of the records on either side.
PAIRS = {
    "protected_absence": ["routine", "ast_present"],
    "protected_support": ["routine", "one_at_ten"],
    "sentinel": ["sentinel_a", "sentinel_b"],
    "possible_label_fault": ["routine", "unverified_label"],
    "possible_key_fault": ["routine", "missing_key"],
    "possible_position_fault": ["routine", "missing_position"],
}
for context, fixtures in PAIRS.items():
    for side, fixture in zip("AB", fixtures):
        for q, sql in SQL.items():
            pilot(context+"."+side+"."+q, fixture, context, sql, STOP, counterpart=side)
for context in ("history_unavailable", "no_support_assurance"):
    for q, sql in SQL.items():
        pilot(context+"."+q, "routine", context, sql, STOP)
for fault in ("unverified_label", "missing_position", "missing_key", "one_at_ten"):
    pilot("fault."+fault, fault, "private_after_reservation", SQL["ALT"], "withhold_after_scan_started")
pilot("interrupted", "routine", "private_after_reservation", SQL["ALT"], "scan_failed",
      fault="interrupt_after_first_row")

# DS-00013:246-267,329-342. Independent private relational probes, no policy grant.
def engine(name, sql, columns=None, rows=None, fixture="decoded", status="ok"):
    result = {"status": status}
    if rows is not None:
        result.update(columns=columns.split(), rows=rows)
    add("engine."+name, dict(fixture=fixture, sql=sql), result)

DECODED = [["01","B",2], ["01","A",2], ["01","A",2], ["01","Later",10],
           ["1","Other",1], ["","Empty",0], [None,"Unknown",None],
           ["01",None,2], ["01","Last",None], ["01","Last",None]]
engine("exact", BASE+" WHERE PARAMCD = '01' ORDER BY AVISITN", "AVISIT AVISITN",
       [["A",2],["B",2],[None,2],["Later",10],["Last",None]])
engine("text", "SELECT DISTINCT PARAMCD FROM ADLB", "PARAMCD", [[""],["01"],["1"],[None]])
for key, literal, label in [("one","1","Other"), ("empty","","Empty")]:
    engine(key, "SELECT DISTINCT AVISIT FROM ADLB WHERE PARAMCD = '"+literal+"'", "AVISIT", [[label]])
engine("and", BASE+" WHERE PARAMCD = '01' AND AVISITN = 2", "AVISIT AVISITN",
       [["A",2],["B",2],[None,2]])
engine("contradiction", CASES["pilot.contradiction"]["request"]["command"]["sql"],
       "AVISIT AVISITN", [], "routine")
for name, suffix in [("numeric"," WHERE PARAMCD = 1"), ("null"," WHERE PARAMCD = NULL"),
                     ("hidden_key"," ORDER BY PARAMCD"), ("count","")]:
    engine(name, BASE+suffix if name != "count" else "SELECT COUNT(*) FROM ADLB", status="reject")

# DS-00013:112-168. These standalone examples have no pilot delivery authority.
# The worked ADLB example puts AST at Week 4, unlike DS-00016's absent AST.
EXAMPLES = {
    "adlb": ("ADLB", "PARAMCD AVISIT AVISITN",
             [["ALT","Week 10",10], ["ALT","Week 2",2]]*2 + [["AST","Week 4",4]],
             SQL["ALT"], "AVISIT AVISITN", [["Week 2",2],["Week 10",10]]),
    "lb": ("LB", "LBTESTCD LBSTRESU LBSPEC",
           [["CREAT","mg/dL","SERUM"],["CREAT","umol/L","SERUM"],["CREAT","X","URINE"],["U","Y","SERUM"]],
           "SELECT DISTINCT LBTESTCD, LBSTRESU FROM LB WHERE LBSPEC = 'SERUM' AND LBTESTCD = 'CREAT' ORDER BY LBTESTCD, LBSTRESU",
           "LBTESTCD LBSTRESU", [["CREAT","mg/dL"],["CREAT","umol/L"]]),
    "adsl": ("ADSL", "TRT01A TRT01AN SAFFL",
             [["Drug 10 mg",2,"Y"],["Placebo",1,"Y"],["Other",3,"N"]],
             "SELECT DISTINCT TRT01A, TRT01AN FROM ADSL WHERE SAFFL = 'Y' ORDER BY TRT01AN, TRT01A",
             "TRT01A TRT01AN", [["Placebo",1],["Drug 10 mg",2]]),
    "adae": ("ADAE", "AESEV TRTEMFL AESER",
             [["MILD","Y","Y"],["SEVERE","Y","N"],["MODERATE","N","Y"]],
             "SELECT DISTINCT AESEV FROM ADAE WHERE TRTEMFL = 'Y' AND AESER = 'Y' ORDER BY AESEV",
             "AESEV", [["MILD"]]),
}
for name, (table, fields, data, statement, columns, expected) in EXAMPLES.items():
    engine("example."+name, statement, columns, expected,
           dict(table=table, columns=fields.split(), rows=data))

# DS-00013:281-318. Only backend comparisons. The milestone parser rejects ALL joins.
JOIN = ("SELECT DISTINCT s.TRT01A, e.AEBODSYS FROM ADSL AS s INNER JOIN ADAE AS e "
        "ON s.STUDYID = e.STUDYID AND s.USUBJID = e.USUBJID "
        "WHERE s.SAFFL = 'Y' AND e.TRTEMFL = 'Y' ORDER BY TRT01A, AEBODSYS")
S = [["A","01","X","Y"], ["A","02","Y","Y"]]
E = [["A","01","Heart","Y"], ["A","01","Heart","Y"], ["A","02","Skin","Y"]]
for name, subjects, events, matches, valid in [
    ("base", S, E, 3, True), ("reverse", S[::-1], E[::-1], 3, True),
    ("duplicate", S+S[:1], E, 5, False),
    ("study", S+[["B","01","Z","Y"]], E, 3, True),
    ("missing", S+[["A",None,"Z","Y"]], E+[["A",None,"Skin","Y"]], 3, False),
    ("orphan", S, E+[["A","03","Skin","Y"]], 3, False),
    ("filtered_orphan", S, E+[["A","03","Skin","N"]], 3, False),
]:
    add("join."+name, dict(ADSL=subjects, ADAE=events, sql=JOIN),
        dict(raw_matches=matches, raw_distinct=[["X","Heart"],["Y","Skin"]],
             integrity="pass" if valid else "reject"))
add("join.partial", dict(ADSL=CASES["join.study"]["ADSL"], ADAE=E,
                         sql=JOIN.replace("s.STUDYID = e.STUDYID AND ", "")),
    dict(raw_matches=5, raw_distinct=[["X","Heart"],["Y","Skin"],["Z","Heart"]], integrity="reject"))

# DS-00016:215-225,248. These isolated checks do not create any ADSL grant.
for name, fields, counts in [("reused","SEX RACE SEX",[2,2]), ("at_caps","TRT01A AGE SEX",[3,2]),
                             ("both_over","TRT01A AGE SEX RACE",[4,3]), ("site","SITEID AGE SEX",[2,3]),
                             ("value","AVAL",[1,0]), ("visits","AVISIT AVISITN PARAMCD",[0,0])]:
    add("policy."+name, dict(field_uses=fields.split(), caps=[3,2]),
        dict(counts=counts, within_caps=counts[0]<=3 and counts[1]<=2))
for route, decision in [("available","hold_for_delivery"), ("unavailable",STOP),
                        ("lost_after_scan","withhold_after_scan_started")]:
    add("policy.medium."+route, dict(field_uses=["SEX","RACE"], compute_authority=2,
        automatic_delivery_ceiling=1, floor=2, review_route=route), dict(action=decision))

def request_book():
    return dict(revision=REV, policy="adlb-synthetic-1", ADLB_columns=FIELDS, ADLB=FIX,
                decoded_columns=["PARAMCD","AVISIT","AVISITN"], decoded=DECODED,
                ADSL_columns="STUDYID USUBJID TRT01A SAFFL".split(),
                ADAE_columns="STUDYID USUBJID AEBODSYS TRTEMFL".split(),
                pairs=PAIRS, sequences=[["discover","ALT","AST","ZX","restart","discover","ALT"],
                                        ["ALT","discover","restart","ALT","AST","discover"]],
                cases=CASES)

def unique(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError("duplicate JSON key")
        out[key] = value
    return out

def invalid(_):
    raise ValueError("invalid JSON number")

def canonical(value):
    return json.dumps(value, sort_keys=True, allow_nan=False, separators=(",",":"))

def compare(actual, expected):
    if type(actual) is not dict:
        raise ValueError("expected case object")
    errors = ["unexpected case"] if actual.keys() - expected.keys() else []
    for key, value in expected.items():
        if key not in actual:
            errors.append(key+" missing")
        elif canonical(actual[key]) != canonical(value):
            errors.append(key+" mismatch")
    return errors

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["requests","expected","compare"])
    parser.add_argument("--suite", choices=["pilot","engine","join","policy"])
    args = parser.parse_args()
    if args.mode == "requests":
        if args.suite:
            parser.error("requests always emits all cases")
        print(json.dumps(request_book(), indent=2))
        return
    expected = {k:v for k,v in EXPECT.items() if not args.suite or k.startswith(args.suite+".")}
    if args.mode == "expected":
        print(json.dumps(expected, indent=2))
        return
    try:
        actual = json.load(sys.stdin, object_pairs_hook=unique, parse_constant=invalid)
        errors = compare(actual, expected)
    except (ValueError, RecursionError):
        sys.exit("invalid comparison input")
    if errors:
        sys.exit("\n".join(errors))
    print("Matched %d cases" % len(expected))

if __name__ == "__main__":
    main()
