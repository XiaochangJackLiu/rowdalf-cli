"""Compact, experiment-only notation. Pass every operation to the same v2 gate."""
import json
import re

RESERVED = r"(?:SELECT|FROM|WHERE|DISTINCT|AND|OR|ORDER|BY|ASC|DESC|NULL|TRUE|FALSE)"
NAME = rf'(?:(?!{RESERVED}\b)[A-Za-z_][A-Za-z_0-9]*|"[A-Za-z_][A-Za-z_0-9]*")'
SCALAR = r"(?:'(?:[^']|'')*'|true|false|-?[0-9]+(?:\.[0-9]+)?(?:[Ee][+-]?[0-9]+)?)"
EQUALITY = rf"{NAME}\s*=\s*{SCALAR}"
FILTER = rf"{EQUALITY}(?:\s+and\s+{EQUALITY})*"
NAMES = rf"{NAME}(?:\s*,\s*{NAME})*"
ORDER = rf"{NAME}(?:\s+asc)?(?:\s*,\s*{NAME}(?:\s+asc)?)*"
EXPRESSION = re.compile(
    rf"\s*(?P<source>{NAME})"
    rf"(?:\s*\|\s*where\s+(?P<where>{FILTER}))?"
    rf"\s*\|\s*(?P<projection>select|distinct)\s+(?P<columns>{NAMES})"
    rf"(?:\s*\|\s*order\s+(?P<order>{ORDER}))?\s*",
    re.IGNORECASE | re.ASCII,
)


def translate(expression):
    if not isinstance(expression, str) or len(expression.encode()) > 65536:
        raise ValueError("invalid pipeline")
    match = EXPRESSION.fullmatch(expression)
    if not match:
        raise ValueError("unsupported pipeline")
    sql = "SELECT "
    if match["projection"].lower() == "distinct":
        sql += "DISTINCT "
    sql += match["columns"] + " FROM " + match["source"]
    if match["where"]:
        sql += " WHERE " + match["where"]
    if match["order"]:
        sql += " ORDER BY " + match["order"]
    return sql


def strict(pairs):
    result = {}
    for k, v in pairs:
        if k in result:
            raise ValueError("duplicate key")
        result[k] = v
    return result


def adapt(raw):
    if len(raw.encode()) > 65536:
        raise ValueError("too long")
    envelope = json.loads(raw, object_pairs_hook=strict)
    if not isinstance(envelope, dict) or set(envelope) != {"version", "command"}:
        raise ValueError("invalid request")
    command = envelope["command"]
    if not isinstance(command, dict) or "pipeline" not in command or "sql" in command:
        raise ValueError("expected one pipeline")
    # Leave every other key and value intact. In particular, never insert
    # DISTINCT, remove a repeated filter or change a requested result mode.
    command["sql"] = translate(command.pop("pipeline"))
    return envelope
