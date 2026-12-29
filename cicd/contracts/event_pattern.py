"""Offline matcher for the EventBridge pattern operators that the security rules use. Anything else is refused.

It follows the published rules: every field of the pattern must match, one value of a list is enough, an array in the
event matches when one element does, and a missing field matches only {"exists": false}. That rule may stand beside other
rules in one list, and it also matches when a parent object of the field is missing.
"""


class PatternError(ValueError):
    pass


def leaf(rule, value):
    """One rule against one scalar of the event."""
    if not isinstance(rule, dict):
        return type(rule) is type(value) and rule == value
    if len(rule) != 1:
        raise PatternError("operator_count")
    operator, wanted = next(iter(rule.items()))
    if operator == "prefix" and isinstance(wanted, str):
        return isinstance(value, str) and value.startswith(wanted)
    if operator == "anything-but" and isinstance(wanted, list) and all(isinstance(item, (str, int)) for item in wanted):
        return value not in wanted
    if operator == "numeric" and isinstance(wanted, list) and len(wanted) in (2, 4):
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return False
        tests = {"=": lambda a, b: a == b, ">": lambda a, b: a > b, ">=": lambda a, b: a >= b, "<": lambda a, b: a < b, "<=": lambda a, b: a <= b}
        return all(tests[wanted[i]](value, wanted[i + 1]) for i in range(0, len(wanted), 2))
    if operator == "exists" and isinstance(wanted, bool):
        return wanted
    raise PatternError("unsupported_operator:" + operator)


def matches(pattern, event):
    """True when every field of the pattern matches the event."""
    for field, rule in pattern.items():
        if field == "$or":
            raise PatternError("unsupported_operator:$or")
        present = isinstance(event, dict) and field in event
        value = event[field] if present else None
        if isinstance(rule, dict):
            elements = value if isinstance(value, list) else [value]
            if not any(matches(rule, element) for element in elements):
                return False
        elif isinstance(rule, list) and rule:
            if not present:
                if {"exists": False} not in rule:
                    return False
                continue
            elements = value if isinstance(value, list) else [value]
            if any(isinstance(element, dict) for element in elements) or not any(leaf(one, element) for one in rule for element in elements):
                return False
        else:
            raise PatternError("pattern_value:" + field)
    return True
