"""Small offline reader of IAM policy statements for the contract tests of this repository.

It follows the published rules for the operators that the project uses: an explicit deny wins, a missing key makes a
positive operator false and a negated operator true, and ...IfExists is true for a missing key. Any other operator,
policy variable or element is refused instead of guessed. The result says how these documents are written. It is no
proof of the AWS decision, which also depends on the account, the session and the service.
"""
import fnmatch
import ipaddress
import json
import re

ELEMENTS = {"Sid", "Effect", "Action", "NotAction", "Resource", "NotResource", "Principal", "Condition"}


class PolicyError(ValueError):
    pass


def need(condition, message):
    if not condition:
        raise PolicyError(message)


def render(text, values):
    """Fill a .json.tftpl template: only ${name} and ${jsonencode(name)} are known."""
    text = re.sub(r"\$\{jsonencode\((\w+)\)\}", lambda m: json.dumps(values[m[1]]), text)
    text = re.sub(r"\$\{(\w+)\}", lambda m: json.dumps(str(values[m[1]]))[1:-1], text)
    need("${" not in text and "%{" not in text, "unknown_template_expression")
    return json.loads(text)


def listed(value):
    return value if isinstance(value, list) else [value]


def matches(patterns, value, fold):
    value = value.lower() if fold else value
    for pattern in listed(patterns):
        pattern = (pattern.lower() if fold else pattern).replace("[", "[[]")
        if fnmatch.fnmatchcase(value, pattern):
            return True
    return False


def compare(kind, wanted, given):
    if kind == "StringEquals":
        return wanted == given
    if kind in ("StringLike", "ArnLike", "ArnEquals"):
        return matches(wanted, given, False)
    if kind == "Bool":
        return wanted.lower() == given.lower()
    if kind == "IpAddress":
        return ipaddress.ip_address(given) in ipaddress.ip_network(wanted)
    if kind == "NumericLessThan":
        return float(given) < float(wanted)
    if kind == "NumericGreaterThan":
        return float(given) > float(wanted)
    raise PolicyError("unsupported_operator:" + kind)


NEGATED = {"StringNotEquals": "StringEquals", "StringNotLike": "StringLike", "ArnNotLike": "ArnLike",
           "ArnNotEquals": "ArnEquals", "NotIpAddress": "IpAddress"}


def holds(condition, context):
    """Every operator and key must hold. Context keys are case-insensitive."""
    context = {key.lower(): value for key, value in context.items()}
    for operator, block in condition.items():
        qualifier, _, name = operator.rpartition(":")
        need(qualifier in ("", "ForAnyValue", "ForAllValues"), "unsupported_operator:" + operator)
        optional, name = name.endswith("IfExists"), name.removesuffix("IfExists")
        for key, wanted in block.items():
            wanted, given = [str(value) for value in listed(wanted)], context.get(key.lower())
            need(not any("${" in value for value in wanted), "policy_variable:" + key)
            if name == "Null":
                need(wanted in (["true"], ["false"]), "null_value")
                result = (given is None) == (wanted == ["true"])
            elif given is None:
                result = optional or name in NEGATED or qualifier == "ForAllValues"
            else:
                kind, given = NEGATED.get(name, name), [str(value) for value in listed(given)]
                hits = [any(compare(kind, one, value) for one in wanted) != (name in NEGATED) for value in given]
                need(qualifier or len(given) == 1, "multivalued_key:" + key)
                result = any(hits) if qualifier == "ForAnyValue" else all(hits)
            if not result:
                return False
    return True


def applies(statement, action, resource, context):
    need(set(statement) <= ELEMENTS and statement["Effect"] in ("Allow", "Deny"), "unsupported_element")
    need(statement.get("Principal", "*") == "*", "principal_not_supported")
    named = matches(statement["Action"], action, True) if "Action" in statement else not matches(statement["NotAction"], action, True)
    target = matches(statement["Resource"], resource, False) if "Resource" in statement else not matches(statement["NotResource"], resource, False)
    return named and target and holds(statement.get("Condition", {}), context)


def decide(statements, action, resource="*", **context):
    """deny, allow or none. Context names use __ for the colon: aws__SourceVpc."""
    context = {key.replace("__", ":"): value for key, value in context.items()}
    effects = {statement["Effect"] for statement in statements if applies(statement, action, resource, context)}
    return "deny" if "Deny" in effects else "allow" if "Allow" in effects else "none"


def denied_by(statements, action, resource="*", **context):
    """Sid of every deny that applies, for readable expectations."""
    context = {key.replace("__", ":"): value for key, value in context.items()}
    return [s["Sid"] for s in statements if s["Effect"] == "Deny" and applies(s, action, resource, context)]
