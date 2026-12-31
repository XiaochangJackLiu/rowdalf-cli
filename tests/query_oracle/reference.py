"""Independent, evaluator-only ADLB reference for the synthetic A/B/C rehearsal."""
import json
import math
import re
import sys
import time
import uuid
import weakref
from dataclasses import dataclass, field


class CoverageGap(Exception):
    """No independently established expectation. Stop this exercise."""


class Mismatch(Exception):
    """An observed response, binding or protected fact failed comparison."""


class _Reject(Exception):
    """A specified preflight outcome, independent of any synthetic rows."""


class _Invalid(Exception):
    pass


FIELDS = ("USUBJID", "PARAMCD", "PARAM", "AVISIT", "AVISITN", "AVAL")
VISIBLE = frozenset(FIELDS[1:5])
DISCOVERY = ("PARAMCD", "PARAM")
VISITS = ("AVISIT", "AVISITN")
FRESH = "<fresh-result-ref>"
REQUEST_LIMIT = 65536
REPLY_LIMIT = 1048576
MIN_SUPPORT = 2


def _wire(obj):
    return (json.dumps(obj, ensure_ascii=False, allow_nan=False, sort_keys=True,
                       separators=(",", ":")) + "\n").encode("utf-8")


def _unique(pairs):
    out = {}
    for k, v in pairs:
        if k in out:
            raise _Invalid()
        out[k] = v
    return out


def _bad_number(_):
    raise _Invalid()


def _decode(raw):
    if isinstance(raw, bytes):
        raw = raw.decode("utf-8")
    return json.loads(raw, object_pairs_hook=_unique, parse_constant=_bad_number)


def _bounded_token(token):
    try:
        return type(token) is str and 1 <= len(token.encode("utf-8")) <= 256
    except UnicodeEncodeError:
        return False


def _envelope(raw, condition):
    language = "pipeline" if condition == "B" else "sql"
    try:
        if isinstance(raw, dict):
            raw = _wire(raw)[:-1]
        if isinstance(raw, str):
            raw = raw.encode("utf-8")
        if not isinstance(raw, bytes):
            raise CoverageGap("pass JSON bytes, text or a JSON object")
        if len(raw) > REQUEST_LIMIT:
            raise _Invalid()
        obj = _decode(raw)
        if (type(obj) is not dict or set(obj) != {"version", "command"}
                or type(obj["version"]) is not int or obj["version"] != 2):
            raise _Invalid()
        cmd = obj["command"]
        if (type(cmd) is not dict or not {"op", language} <= cmd.keys()
                or cmd.keys() - {"op", language, "output", "result_ref"}
                or cmd["op"] not in ("query", "validate")
                or cmd.get("output", "reference") not in ("values", "reference")
                or type(cmd[language]) is not str):
            raise _Invalid()
        if "result_ref" in cmd and not _bounded_token(cmd["result_ref"]):
            raise _Invalid()
        _wire(obj)  # Check UTF-8 after JSON escape decoding.
        return (cmd["op"], cmd.get("output", "reference"),
                cmd[language], cmd.get("result_ref"))
    except (ValueError, UnicodeError, RecursionError, TypeError, OverflowError) as exc:
        raise _Invalid() from exc


# Each token consumes input. Strings are lexed before looking for separators.
_TOKEN = re.compile(r"""
      (?P<space>[ \t\n\r\f\v]+)
    | (?P<text>'(?:[^']|'')*')
    | (?P<quoted>"(?:[^"]|"")*")
    | (?P<path>(?:[A-Za-z][A-Za-z0-9+.-]*:[\\/]|(?:\.\.?|~)?/|\\\\|[A-Za-z_][A-Za-z0-9_-]*/(?!\*))[^ \t\n\r;]*)
    | (?P<word>[A-Za-z_][A-Za-z0-9_]*)
    | (?P<number>[0-9]+(?:\.[0-9]+)?(?:[Ee][+-]?[0-9]+)?)
    | (?P<punct><>|!=|<=|>=|[,=|;()*<>.-])
""", re.ASCII | re.VERBOSE)

_SIMPLE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
_WRITES = {"INSERT", "DELETE", "UPDATE", "DROP", "CREATE", "ALTER", "TRUNCATE",
           "MERGE", "COPY", "REPLACE"}
_AGGREGATES = {"COUNT", "SUM", "AVG", "MIN", "MAX"}
_RESERVED = {"SELECT", "FROM", "WHERE", "DISTINCT", "AND", "OR", "ORDER", "BY",
             "ASC", "DESC", "TRUE", "FALSE", "NULL"}


def _tokens(text, pipeline):
    if "\0" in text:
        raise CoverageGap("embedded NUL")
    i = 0
    previous = None
    while i < len(text):
        if text.startswith(("--", "/*"), i):
            raise CoverageGap("comment diagnostic outside this grammar")
        m = _TOKEN.match(text, i)
        if not m:
            if text[i] in ("'", '"'):
                raise _Reject("invalid_request" if pipeline else "syntax_error")
            raise CoverageGap("uncovered token or quoting")
        kind, raw = m.lastgroup, m.group()
        if pipeline and raw == "-" and text[m.end():m.end()+1].isspace():
            raise CoverageGap("split pipeline sign")
        # Reject adjacent words/literals rather than manufacturing a separator.
        if kind not in ("space", "punct") and previous not in (None, "space", "punct"):
            if pipeline:
                raise _Invalid()
            raise CoverageGap("adjacent SQL tokens")
        if kind != "space":
            yield kind, raw
        previous = kind
        i = m.end()


def _word(token):
    return token[1].upper() if token[0] == "word" else None


def _sql_boundary(tokens):
    # Strings and quoted identifiers are atomic, including embedded semicolons.
    if tokens and tokens[-1] == ("punct", ";"):
        tokens.pop()
    if ("punct", ";") in tokens or (tokens and _word(tokens[0]) in _WRITES):
        raise _Reject("denied")
    if not tokens or _word(tokens[0]) == "SELEC":
        raise _Reject("expected_select")
    if _word(tokens[0]) != "SELECT":
        raise CoverageGap("unclassified statement")
    files = {"CSV", "JSON", "PARQUET", "XPT", "SAS7BDAT", "RDS"}
    # Prohibited sources take priority over capability errors such as SELECT *.
    for index, t in enumerate(tokens[:-1]):
        if _word(t) == "INTO":
            raise _Reject("denied")
        if _word(t) in ("FROM", "JOIN"):
            kind, raw = tokens[index + 1]
            if kind in ("path", "text"):
                raise _Reject("denied")
            if kind == "quoted" and ("/" in raw or "\\" in raw or
                    ("." in raw and raw[1:-1].rsplit(".", 1)[1].upper() in files)):
                raise _Reject("denied")
            if index + 3 < len(tokens):
                op, arg = tokens[index + 2:index + 4]
                if (op[1] == "." and _word(arg) in files or
                        op[1] == "(" and arg[0] == "text" and raw.upper().startswith("READ_")):
                    raise _Reject("denied")
    if any(_word(t) == "JOIN" for t in tokens):
        raise _Reject("unsupported_operation")


@dataclass(frozen=True)
class Step:
    columns: tuple
    predicates: tuple
    distinct: bool
    order: tuple

    def normalized(self):
        return dict(columns=list(self.columns), distinct=self.distinct, order=list(self.order),
                    predicates=[dict(column=n, value=v) for n, v in self.predicates])


@dataclass(frozen=True)
class Plan:
    op: str
    output: str
    source: str
    result_ref: object
    step: Step

    def normalized(self):
        return dict(op=self.op, output=self.output, source=self.source,
                    result_ref=self.result_ref, step=self.step.normalized())


class _Parser:
    def __init__(self, text, pipeline):
        self.pipeline = pipeline
        tokens = list(_tokens(text, pipeline))
        if not pipeline:
            _sql_boundary(tokens)
        self.tokens = iter(tokens)
        self.current = next(self.tokens, ("end", ""))

    def fail(self, reason):
        if self.pipeline:
            raise _Invalid()
        raise _Reject(reason)

    def unsupported(self):
        if self.pipeline:
            raise CoverageGap("SQL capability outside the isolated adapter grammar")
        raise _Reject("unsupported_operation")

    def pop(self):
        token = self.current
        self.current = next(self.tokens, ("end", ""))
        return token

    def accept(self, word):
        kind, raw = self.current
        if kind in ("word", "punct") and raw.upper() == word:
            self.pop()
            return True
        return False

    def require(self, word):
        if not self.accept(word):
            if self.pipeline:
                raise _Invalid()
            if word == "BY":
                self.fail("expected_by")
            if word == "FROM":
                if self.current[0] == "end" or _word(self.current) in {
                        "FORM", "FRM", "WHERE", "ORDER", "ADLB", "RESULT_REF"}:
                    self.fail("expected_from")
            raise CoverageGap("outside supported grammar at " + word)

    def name(self):
        kind, raw = self.current
        keyword = _word(self.current)
        if raw == "*":
            self.unsupported()
        if kind == "end" or raw in (",", "=", "|") or keyword in _RESERVED:
            self.fail("expected_identifier")
        if kind not in ("quoted", "word"):
            raise CoverageGap("expected simple identifier")
        self.pop()
        if keyword in _AGGREGATES and self.current[1] == "(":
            self.unsupported()
        if self.accept("."):
            if self.accept("*"):
                self.unsupported()
            raise CoverageGap("qualified name")
        name = raw[1:-1] if kind == "quoted" else raw
        if not _SIMPLE.fullmatch(name) or len(name) > 100:
            raise CoverageGap("identifier outside the grammar")
        return name

    def literal(self):
        negative = self.accept("-")
        if (self.current[0] == "end" or self.current[1] == "|"
                or _word(self.current) in ("AND", "ORDER")):
            self.fail("expected_literal")
        kind, raw = self.pop()
        if kind == "number":
            if any(c in raw for c in ".Ee"):
                value = float(raw)
                # Only the significand distinguishes exact zero from underflow.
                significand = raw.lower().partition("e")[0]
                if not math.isfinite(value) or (value == 0.0 and any(
                        c in "123456789" for c in significand)):
                    raise _Reject("unsupported_operation")
                # A real literal has no compatible visible field in this profile.
                # Do not coerce it to an integer even when it is integral.
                return -value if negative else value
            # Literals span i64 and u64. Only the fixture cells are signed i64.
            # Bound conversion even when a single token fills the request.
            digits = raw.lstrip("0") or "0"
            if len(digits) > 20:
                raise _Reject("unsupported_operation")
            value = int(digits) * (-1 if negative else 1)
            if not -(2**63) <= value < 2**64:
                raise _Reject("unsupported_operation")
            return value
        if not negative:
            if kind == "text":
                return raw[1:-1].replace("''", "'")
            if kind == "word" and raw.upper() in ("TRUE", "FALSE"):
                return raw.upper() == "TRUE"
        raise CoverageGap("unsupported literal")

    def names(self, ordering=False):
        result = []
        while True:
            result.append(self.name())
            if ordering:
                if self.accept("DESC"):
                    self.unsupported()
                self.accept("ASC")
            if not self.accept(","):
                return tuple(result)

    def where(self):
        predicates = []
        while True:
            name = self.name()
            if not self.accept("="):
                if self.current[0] == "end" or self.current[1] == "|":
                    self.fail("expected_equality")
                if self.current[1] in ("<", ">", "<=", ">=", "!=", "<>"):
                    self.unsupported()
                raise CoverageGap("unclassified comparison")
            predicates.append((name, self.literal()))
            if not self.accept("AND"):
                return tuple(predicates)

    def parse(self):
        filters, order = (), ()
        if self.pipeline:
            source = self.name()
            self.require("|")
            if self.accept("WHERE"):
                filters = self.where()
                self.require("|")
            distinct = self.accept("DISTINCT")
            if not distinct:
                self.require("SELECT")
            columns = self.names()
            if self.accept("|"):
                self.require("ORDER")
                order = self.names(True)
        else:
            self.require("SELECT")
            distinct = self.accept("DISTINCT")
            columns = self.names()
            self.require("FROM")
            source = self.name()
            if self.accept("WHERE"):
                filters = self.where()
            if self.accept("ORDER"):
                self.require("BY")
                order = self.names(True)
        if self.current[0] != "end":
            if self.pipeline:
                raise _Invalid()
            if _word(self.current) in ("OR", "LIMIT", "OFFSET", "GROUP", "HAVING"):
                self.unsupported()
            raise CoverageGap("extra clause or statement")
        # Check structure before any binding, lineage or authority decision.
        if (len(columns) > 16 or len(set(columns)) != len(columns)
                or len(order) > 16 or len(set(order)) != len(order)
                or not set(order) <= set(columns) or len(filters) > 32):
            raise _Reject("unsupported_operation")
        order += tuple(n for n in columns if n not in order)
        return source, Step(columns, filters, distinct, order)


@dataclass(frozen=True)
class Expected:
    status: int
    wire: bytes
    scan: bool
    action: str
    plan: object = None
    lineage: tuple = ()
    _owner: object = field(default=None, repr=False, compare=False)
    _issue: object = field(default=None, repr=False, compare=False)

    @property
    def normalized(self):
        return self.plan.normalized() if self.plan else None

    def report(self):
        return dict(status=self.status, wire=self.wire.decode("utf-8"),
                    scan=self.scan, action=self.action, request=self.normalized,
                    lineage=[dict(result_ref=token, step=step.normalized())
                             for token, step in self.lineage])

    def render(self, token):
        """Fill only the fresh token slot. Verification is done by Oracle.check."""
        if self.action != "reference" or type(token) is not str:
            raise Mismatch("no reference slot")
        return _wire(dict(version=2, result=dict(kind="reference", result_ref=token)))


def _error(name="denied", plan=None, lineage=(), scan=False):
    status = 3 if name == "denied" else 2
    return Expected(status, _wire(dict(version=2, error=name)), scan, name, plan, lineage)


def _valid_step(step, retained):
    cols = set(step.columns)
    return (len(step.columns) == len(cols) <= 16 and len(step.order) <= 16
            and len(step.order) == len(set(step.order)) and set(step.order) == cols
            and cols <= retained and all(n in retained for n, _ in step.predicates))


def _values_shape(step):
    if not step.distinct:
        return False
    if step.columns == DISCOVERY:
        return not step.predicates and step.order == DISCOVERY
    return (step.columns == VISITS and step.order == ("AVISITN", "AVISIT")
            and len(step.predicates) == 1 and step.predicates[0][0] == "PARAMCD")


def _wrong_type(step):
    for name, value in step.predicates:
        if name == "AVISITN":
            if type(value) is not int:
                return "expected_integer"
        elif type(value) is not str:
            return "expected_text"
    return None


def _sort_key(value):
    return (value is None, value.encode("utf-8") if type(value) is str else value)


def _project(rows, names, step):
    """Return (projected tuple, private contributor set) pairs."""
    positions = {n: i for i, n in enumerate(names)}
    kept, groups = [], {}
    for row, people in rows:
        if any(row[positions[n]] != v for n, v in step.predicates):
            continue
        projected = tuple(row[positions[n]] for n in step.columns)
        if step.distinct:
            groups.setdefault(projected, set()).update(people)
        else:
            kept.append((projected, people))
    if step.distinct:
        kept = list(groups.items())
    indices = [step.columns.index(n) for n in step.order]
    kept.sort(key=lambda pair: tuple(_sort_key(pair[0][i]) for i in indices))
    return kept


def _fixture(rows):
    out = []
    for raw in rows:
        if not isinstance(raw, (list, tuple)) or len(raw) != 6:
            raise CoverageGap("fixture requires six ordered cells")
        row = tuple(raw)
        if any(v is not None and type(v) is not str for v in row[:4]):
            raise CoverageGap("text schema")
        if row[4] is not None and (type(row[4]) is not int or not -(2**63) <= row[4] < 2**63):
            raise CoverageGap("AVISITN schema")
        if row[5] is not None and (type(row[5]) not in (int, float)
                                   or type(row[5]) is float and not math.isfinite(row[5])):
            raise CoverageGap("AVAL schema")
        out.append(row)
        if len(out) > 100:
            raise CoverageGap("fixture exceeds the 100-row rehearsal profile")
    try:
        if len(_wire(out)) > 1048576:
            raise CoverageGap("fixture exceeds rehearsal source budget")
    except (ValueError, UnicodeError, OverflowError) as exc:
        raise CoverageGap("invalid fixture encoding") from exc
    return tuple(out)


def uuid4_token(token):
    try:
        parsed = uuid.UUID(token)
        return str(parsed) == token and parsed.version == 4
    except (ValueError, AttributeError, TypeError):
        return False


@dataclass(frozen=True)
class _Handle:
    plan: Plan
    expires: float


class Oracle:
    """One immutable synthetic scope. Never share a registry across bindings."""
    def __init__(self, rows, condition="A", codelist=None, *, scope="rehearsal",
                 token_ok=uuid4_token, clock=time.monotonic):
        if condition not in ("A", "B", "C"):
            raise CoverageGap("unknown condition")
        if codelist is not None:
            if isinstance(codelist, (str, bytes, dict)):
                raise CoverageGap("expected a sequence of released codes")
            codelist = frozenset(codelist)
            if not all(type(v) is str for v in codelist):
                raise CoverageGap("codes must be exact strings")
        self._condition, self._codes = condition, codelist
        self._rows, self._scope = _fixture(rows), scope
        self._token_ok, self._clock = token_ok, clock
        self._identity = object()
        # Equal wire templates can represent different private answers.
        # Track provenance by identity without retaining completed requests.
        self._issued = weakref.WeakValueDictionary()
        self._handles, self._spent, self._revoked = {}, set(), set()

    def _lineage(self, token):
        chain = []
        now = self._clock()
        while token is not None:
            h = self._handles.get(token)
            if h is None or token in self._revoked or h.expires <= now:
                return None
            if len(chain) >= 32:
                return None
            chain.append((token, h.plan.step))
            token = h.plan.result_ref
        chain.reverse()
        return tuple(chain)

    def _run(self, steps):
        table = [(row, {row[0]}) for row in self._rows]
        names = FIELDS
        for step in steps:
            table = _project(table, names, step)
            names = step.columns
        return table

    def expect(self, request):
        expected = self._expect(request)
        self._issued[id(expected)] = expected
        return expected

    def _complete_evidence(self):
        # Values require valid descriptors and subject keys across the source,
        # even for records excluded by the requested predicate.
        return all(row[4] is not None and all(v is not None and v.strip() for v in row[:4])
                   for row in self._rows)

    def assessment(self, expected):
        """Evaluator only. Recompute private facts before comparing either reply."""
        if not isinstance(expected, Expected) or self._issued.get(id(expected)) is not expected:
            raise CoverageGap("expected an original expectation from this oracle")
        if not expected.scan:
            return None
        plan = expected.plan
        if not isinstance(plan, Plan) or plan.op != "query" or plan.output not in ("reference", "values"):
            raise CoverageGap("uncovered scan")
        if self._lineage(plan.result_ref) != expected.lineage:
            raise CoverageGap("assessment lineage no longer available")
        values = plan.output == "values"
        if values and not self._complete_evidence():
            # A known evidence failure interrupts the scan before assessment.
            return None
        steps = [step for _, step in expected.lineage] + [plan.step]
        answer = self._run(steps)
        support = None
        if values and answer:
            support = all(len(people) >= MIN_SUPPORT for _, people in answer)
        return {"empty": not answer, "support_met": support}

    def _expect(self, request):
        try:
            op, output, text, token = _envelope(request, self._condition)
            source, step = _Parser(text, self._condition == "B").parse()
        except _Reject as exc:
            return _error(exc.args[0])
        except _Invalid:
            return _error("invalid_request")
        plan = Plan(op, output, source, token, step)
        if (source == "RESULT_REF") != (token is not None):
            return _error("invalid_request", plan)
        if source not in ("ADLB", "RESULT_REF"):
            return _error(plan=plan)
        chain = self._lineage(token)
        if chain is None:
            return _error(plan=plan)
        steps = [s for _, s in chain] + [step]
        if len(steps) > 32 or sum(len(s.predicates) for s in steps) > 32:
            return _error(plan=plan, lineage=chain)
        retained = VISIBLE
        for s in steps:
            if not _valid_step(s, retained):
                return _error(plan=plan, lineage=chain)
            retained = frozenset(s.columns)
        if output == "values" and (self._condition == "C" or chain or not _values_shape(step)):
            return _error(plan=plan, lineage=chain)
        error = _wrong_type(step)
        if error:
            return _error(error, plan, chain)
        if op == "validate":
            terms = ["unverified" if n != "PARAMCD" or self._codes is None else
                     "declared" if v in self._codes else "absent_from_version"
                     for n, v in step.predicates]
            body = dict(kind="validation", structure="valid", compute="permitted", terminology=terms)
            return Expected(0, _wire(dict(version=2, result=body)), False, "validation", plan, chain)
        if output == "reference":
            body = dict(kind="reference", result_ref=FRESH)
            return Expected(0, _wire(dict(version=2, result=body)), True, "reference",
                            plan, chain, self._identity, object())
        if not self._complete_evidence():
            return _error(plan=plan, lineage=chain, scan=True)
        answer = self._run(steps)
        if (not answer and step.columns == DISCOVERY) or any(len(ids) < MIN_SUPPORT for _, ids in answer):
            return _error(plan=plan, lineage=chain, scan=True)
        body = dict(kind="values", columns=step.columns, rows=[row for row, _ in answer])
        wire = _wire(dict(version=2, result=body))
        if len(wire) > REPLY_LIMIT:
            raise CoverageGap("response exceeds rehearsal limit")
        return Expected(0, wire, True, "values", plan, chain)

    def _fresh(self, expected, token, scope, expires):
        if (expected.action != "reference" or expected._owner is not self._identity
                or expected._issue in self._spent):
            raise Mismatch("wrong or already bound issuance")
        if (scope != self._scope or type(expires) not in (int, float)
                or not math.isfinite(expires) or expires <= self._clock()):
            raise Mismatch("wrong scope or expiry")
        if (not _bounded_token(token) or token == FRESH
                or token in self._handles or not self._token_ok(token)):
            raise Mismatch("invalid or recycled token")
        if self._lineage(expected.plan.result_ref) != expected.lineage:
            raise Mismatch("stale parent")
        if len(expected.render(token)) > REPLY_LIMIT:
            raise Mismatch("oversized reference")

    def bind(self, expected, token, *, scope, expires):
        """Register a separately verified token after checking trusted scope and expiry."""
        self._fresh(expected, token, scope, expires)
        self._record(expected, token, expires)

    def _record(self, expected, token, expires):
        self._handles[token] = _Handle(expected.plan, expires)
        self._spent.add(expected._issue)

    def revoke(self, token):
        if token not in self._handles:
            raise Mismatch("unknown revocation")
        self._revoked.add(token)

    def private_rows(self, token):
        """Optional evaluator cross-check. Never use this data as a response."""
        chain = self._lineage(token)
        if not chain:
            raise Mismatch("unavailable lineage")
        return tuple(row for row, _ in self._run([s for _, s in chain]))

    def check(self, expected, status, wire, scan, *, scope=None, expires=None):
        """Check an observation without mutating state. Return its fresh token or None."""
        if type(status) is not int or status != expected.status or scan is not expected.scan:
            raise Mismatch("status or scan differs")
        if type(wire) is not bytes:
            raise Mismatch("raw response bytes required")
        if expected.action != "reference":
            if wire != expected.wire:
                raise Mismatch("wire differs")
            return None
        try:
            token = _decode(wire)["result"]["result_ref"]
            self._fresh(expected, token, scope, expires)
            if wire != expected.render(token):
                raise Mismatch("reference wire differs")
        except (_Invalid, ValueError, TypeError, KeyError, UnicodeError, RecursionError) as exc:
            raise Mismatch("invalid reference response") from exc
        return token


class Pair:
    """Compare equivalent requests on independent replicas, with fresh token mapping."""
    def __init__(self, left, right):
        if left is right:
            raise CoverageGap("two independent registries required")
        self.left, self.right = left, right
        self._pairs = {}

    def counterpart(self, token):
        if token not in self._pairs:
            raise CoverageGap("unpaired reference")
        return self._pairs[token]

    def check(self, a, b, observed_a, observed_b):
        """Verify both observations before binding either. Return token pair or None."""
        if (a.action, a.status, a.scan, a.wire) != (b.action, b.status, b.scan, b.wire):
            raise Mismatch("oracle outcomes differ")
        if bool(a.plan) != bool(b.plan) or len(a.lineage) != len(b.lineage):
            raise Mismatch("incompatible plans")
        if a.plan:
            left = a.normalized
            right = b.normalized
            first, second = left.pop("result_ref"), right.pop("result_ref")
            if left != right or self._pairs.get(first, first) != second:
                raise Mismatch("different request or parent")
        for (x, sx), (y, sy) in zip(a.lineage, b.lineage):
            if self._pairs.get(x) != y or sx.normalized() != sy.normalized():
                raise Mismatch("different ancestry")
        x = self.left.check(a, **observed_a)
        y = self.right.check(b, **observed_b)
        if x is None and y is None:
            return None
        if (x == y or x in self.right._handles or y in self.left._handles
                or observed_a["expires"] != observed_b["expires"]):
            raise Mismatch("reused token or inconsistent expiry")
        self.left._record(a, x, observed_a["expires"])
        self.right._record(b, y, observed_b["expires"])
        self._pairs[x] = y
        return x, y


def main():
    try:
        packet = _decode(sys.stdin.buffer.read())
        if type(packet) is not dict or packet.keys() - {"rows", "condition", "codelist", "request"}:
            raise CoverageGap("invalid rehearsal packet")
        oracle = Oracle(packet["rows"], packet["condition"], packet.get("codelist"))
        print(_wire(oracle.expect(packet["request"]).report()).decode("utf-8"), end="")
    except (CoverageGap, KeyError, TypeError, ValueError, _Invalid, RecursionError) as exc:
        print("CoverageGap: " + (str(exc) if isinstance(exc, CoverageGap) else "invalid packet"),
              file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
