"""Small offline evaluator for the CEL expressions of the admission policies in this repository.

It knows only what the committed policies use and refuses everything else: || && ! == != in, a condition with ? and :,
names, fields, indexes, string, number and list literals, has(), size(), and the methods all, exists, startsWith,
endsWith, matches and contains. A missing field is an error, as in Kubernetes, and `judge` turns every error into a
refusal (failurePolicy Fail). The result is no proof of the decision of an API server.
"""
import re

TOKEN = re.compile(r"\s*(?:(\d+)|('(?:[^'\\]|\\.)*'|\"(?:[^\"\\]|\\.)*\")|([A-Za-z_]\w*)|(\|\||&&|==|!=|[!?:.,()\[\]]))")
WORDS = {"true": True, "false": False, "null": None}


class CelError(ValueError):
    pass


def need(condition, message):
    if not condition:
        raise CelError(message)


class Parser:
    def __init__(self, text):
        self.tokens, position = [], 0
        while position < len(text.rstrip()):
            match = TOKEN.match(text, position)
            need(match is not None, "token:" + text[position:position + 20])
            kind = next(i for i in range(1, 5) if match[i] is not None)
            self.tokens.append((kind, match[kind]))
            position = match.end()
        self.place = 0

    def peek(self):
        return self.tokens[self.place][1] if self.place < len(self.tokens) and self.tokens[self.place][0] != 2 else None

    def take(self, wanted=None):
        need(self.place < len(self.tokens), "end")
        kind, value = self.tokens[self.place]
        need(wanted is None or (kind != 2 and value == wanted), "expected:" + str(wanted))
        self.place += 1
        return kind, value

    def whole(self):
        node = self.choice()
        need(self.place == len(self.tokens), "rest:" + str(self.tokens[self.place:][:1]))
        return node

    def choice(self):
        test = self.either()
        if self.peek() != "?":
            return test
        self.take("?")
        yes = self.choice()
        self.take(":")
        no = self.choice()
        return lambda env: yes(env) if truth(test(env)) else no(env)

    def either(self):
        parts = [self.both()]
        while self.peek() == "||":
            self.take()
            parts.append(self.both())
        return parts[0] if len(parts) == 1 else lambda env: any(truth(part(env)) for part in parts)

    def both(self):
        parts = [self.relation()]
        while self.peek() == "&&":
            self.take()
            parts.append(self.relation())
        return parts[0] if len(parts) == 1 else lambda env: all(truth(part(env)) for part in parts)

    def relation(self):
        left = self.unary()
        operator = self.peek()
        if operator not in ("==", "!=", "in"):
            return left
        self.take()
        right = self.unary()
        if operator == "in":
            return lambda env: left(env) in right(env)
        return lambda env: (left(env) == right(env)) == (operator == "==")

    def unary(self):
        if self.peek() == "!":
            self.take()
            inner = self.unary()
            return lambda env: not truth(inner(env))
        return self.member()

    def member(self):
        kind, value = self.take()
        if kind == 1:
            node = lambda env, number=int(value): number  # noqa: E731
        elif kind == 2:
            node = lambda env, text=re.sub(r"\\(.)", r"\1", value[1:-1]): text  # noqa: E731
        elif value == "(":
            node = self.choice()
            self.take(")")
        elif value == "[":
            rows = self.arguments("]")
            node = lambda env: [row(env) for row in rows]  # noqa: E731
        elif kind == 3 and self.peek() == "(":
            need(value in ("has", "size"), "function:" + value)
            self.take("(")
            node = self.presence() if value == "has" else self.length()
        else:
            need(kind == 3, "value:" + value)
            node = lambda env, name=value: WORDS[name] if name in WORDS else lookup(env, name)  # noqa: E731
        while self.peek() in (".", "["):
            _, sign = self.take()
            if sign == "[":
                index = self.choice()
                self.take("]")
                node = lambda env, base=node, index=index: lookup(base(env), index(env))  # noqa: E731
                continue
            name = self.take()[1]
            node = self.method(node, name) if self.peek() == "(" else (lambda env, base=node, name=name: lookup(base(env), name))
        return node

    def arguments(self, end):
        rows = []
        while self.peek() != end:
            rows.append(self.choice())
            if self.peek() == ",":
                self.take()
        self.take(end)
        return rows

    def presence(self):
        """has(a.b.c): every step before the last one must exist."""
        names = [self.take()[1]]
        while self.peek() == ".":
            self.take()
            names.append(self.take()[1])
        self.take(")")
        need(len(names) > 1, "has")

        def node(env):
            value = env
            for name in names[:-1]:
                value = lookup(value, name)
            return isinstance(value, dict) and names[-1] in value
        return node

    def length(self):
        row, = self.arguments(")")
        return lambda env: len(row(env))

    def method(self, base, name):
        self.take("(")
        if name in ("all", "exists"):
            variable = self.take()[1]
            self.take(",")
            inner = self.choice()
            self.take(")")
            test = all if name == "all" else any
            return lambda env: test(truth(inner({**env, variable: row})) for row in base(env))
        methods = {"startsWith": str.startswith, "endsWith": str.endswith, "contains": str.__contains__, "matches": lambda text, pattern: re.search(pattern, text) is not None}
        need(name in methods, "method:" + name)
        row, = self.arguments(")")
        return lambda env: methods[name](base(env), row(env))


def truth(value):
    need(isinstance(value, bool), "not_a_boolean")
    return value


def lookup(value, name):
    if isinstance(value, dict) and name in value:
        return value[name]
    if isinstance(value, list) and type(name) is int and 0 <= name < len(value):
        return value[name]
    raise CelError("no_such_field:" + str(name))


def evaluate(expression, **names):
    return truth(Parser(expression).whole()(names))


def selected(selector, labels):
    if not selector:
        return True
    need(set(selector) == {"matchLabels"}, "selector")
    return all(labels.get(key) == value for key, value in selector["matchLabels"].items())


def judge(policies, *, resource, operation, user, groups=(), name="x", namespace=None, labels=None, object=None, old=None, group="", version="v1"):
    """Names of the policies that refuse this request. `policies` holds each policy with its binding."""
    kind, _, sub = resource.partition("/")
    request = {"operation": operation, "name": name, "namespace": namespace, "subResource": sub, "userInfo": {"username": user, "groups": list(groups)}}
    names = {"request": request, "object": object, "oldObject": old, "namespaceObject": {"metadata": {"labels": labels or {}}}}
    refused = []
    for policy, binding in policies:
        need(policy["spec"]["failurePolicy"] == "Fail" and binding["spec"]["validationActions"] == ["Deny"] and binding["spec"]["policyName"] == policy["metadata"]["name"], "policy_form")
        rules = policy["spec"]["matchConstraints"]["resourceRules"]
        if not any(group in rule["apiGroups"] and operation in rule["operations"] and resource in rule["resources"] and ("*" in rule["apiVersions"] or version in rule["apiVersions"]) for rule in rules):
            continue
        if not selected(binding["spec"].get("matchResources", {}).get("namespaceSelector"), labels or {}):
            continue
        try:
            if not all(evaluate(row["expression"], **names) for row in policy["spec"].get("matchConditions", [])):
                continue
            passed = all(evaluate(row["expression"], **names) for row in policy["spec"]["validations"])
        except CelError:
            passed = False
        if not passed:
            refused.append(policy["metadata"]["name"])
    return refused
