"""Small offline runner for the Step Functions definitions of this repository (Amazon States Language with JSONPath).

It knows only what the committed definitions use and refuses everything else, so that a test never passes by a guess:
Task, Choice, Pass, Wait, Succeed and Fail; simple paths with names, quoted names, one index and a deep search; seven
intrinsic functions. A Task calls the handler of the test. The result shows how a definition is written. It is no proof
of the AWS service.
"""
import copy
import hashlib
import json
import re

STATE_FIELDS = {
    "Task": {"Type", "Resource", "Parameters", "ResultSelector", "ResultPath", "TimeoutSeconds", "Retry", "Catch", "Next", "End"},
    "Choice": {"Type", "Choices", "Default"}, "Pass": {"Type", "Parameters", "Result", "ResultPath", "Next", "End"},
    "Wait": {"Type", "Seconds", "Next"}, "Succeed": {"Type"}, "Fail": {"Type", "Error", "Cause", "ErrorPath", "CausePath"}}
MISSING = object()
STEP = re.compile(r"\.\.(\w+)|\.([A-Za-z_][\w-]*)|\['([^']+)'\]|\[(\d+)\]")


class DefinitionError(ValueError):
    pass


class TaskError(Exception):
    def __init__(self, name, cause=""):
        super().__init__(name)
        self.name, self.cause = name, cause


def need(condition, message):
    if not condition:
        raise DefinitionError(message)


def render(text, values):
    text = re.sub(r"\$\{(\w+)\}", lambda m: json.dumps(str(values[m[1]]))[1:-1], text)
    need("${" not in text, "unknown_template_expression")
    return json.loads(text)


def look(path, data, context):
    """Value of a path, or MISSING."""
    need(path.startswith("$"), "path:" + path)
    value, rest = (context, path[2:]) if path.startswith("$$") else (data, path[1:])
    position = 0
    while position < len(rest):
        step = STEP.match(rest, position)
        need(step is not None, "path:" + path)
        position = step.end()
        if step[1]:
            return found(value, step[1])
        name = step[2] or step[3]
        if name is not None:
            if not isinstance(value, dict) or name not in value:
                return MISSING
            value = value[name]
        elif not isinstance(value, list) or int(step[4]) >= len(value):
            return MISSING
        else:
            value = value[int(step[4])]
    return value


def found(value, name):
    rows = []
    if isinstance(value, dict):
        rows += [value[name]] if name in value else []
        value = list(value.values())
    if isinstance(value, list):
        for row in value:
            rows += found(row, name)
    return rows


def intrinsic(text, data, context):
    call = re.fullmatch(r"States\.(\w+)\((.*)\)", text, re.S)
    need(call is not None, "intrinsic:" + text)
    parts = [evaluate(part, data, context) for part in split(call[2])]
    if call[1] == "Format":
        need(parts[0].count("{}") == len(parts) - 1, "format_arguments")
        for part in parts[1:]:
            parts[0] = parts[0].replace("{}", part if isinstance(part, str) else json.dumps(part), 1)
        return parts[0]
    if call[1] == "Hash":
        return hashlib.new({"SHA-256": "sha256", "MD5": "md5"}[parts[1]], str(parts[0]).encode()).hexdigest()
    if call[1] == "MathAdd":
        return parts[0] + parts[1]
    need(call[1] == "Array", "intrinsic:" + call[1])
    return parts


def split(text):
    parts, depth, quoted, last = [], 0, False, 0
    for position, letter in enumerate(text):
        quoted ^= letter == "'"
        depth += 0 if quoted else (letter == "(") - (letter == ")")
        if letter == "," and depth == 0 and not quoted:
            parts.append(text[last:position].strip())
            last = position + 1
    return parts + [text[last:].strip()]


def evaluate(text, data, context):
    if text.startswith("States."):
        return intrinsic(text, data, context)
    if text.startswith("'"):
        return text[1:-1]
    if re.fullmatch(r"-?\d+", text):
        return int(text)
    value = look(text, data, context)
    need(value is not MISSING, "States.Runtime:" + text)
    return value


def fill(template, data, context):
    if isinstance(template, dict):
        return {(key[:-2] if key.endswith(".$") else key): (copy.deepcopy(evaluate(value, data, context)) if key.endswith(".$") else fill(value, data, context))
                for key, value in template.items()}
    return [fill(value, data, context) for value in template] if isinstance(template, list) else template


def holds(rule, data, context):
    if "And" in rule:
        return all(holds(row, data, context) for row in rule["And"])
    if "Or" in rule:
        return any(holds(row, data, context) for row in rule["Or"])
    value = look(rule["Variable"], data, context)
    (operator, wanted), = [(key, row) for key, row in rule.items() if key not in ("Variable", "Next")]
    if operator == "IsPresent":
        return (value is not MISSING) == wanted
    need(value is not MISSING, "States.Runtime:" + rule["Variable"])
    if operator == "TimestampLessThanPath":
        return value < look(wanted, data, context)
    if operator == "NumericGreaterThanEquals":
        return value >= wanted
    need(operator in ("StringEquals", "BooleanEquals"), "operator:" + operator)
    return value == wanted


def store(state, data, result):
    path = state.get("ResultPath", "$")
    if path is None:
        return data
    if path == "$":
        return result
    need(re.fullmatch(r"\$\.\w+", path) is not None, "result_path:" + path)
    return {**data, path[2:]: result}


def check(definition):
    """Every state is known, reachable and leads to an existing one."""
    states, seen, waiting = definition["States"], set(), [definition["StartAt"]]
    while waiting:
        name = waiting.pop()
        if name in seen:
            continue
        need(name in states, "missing_state:" + name)
        seen.add(name)
        state = states[name]
        need(set(state) <= STATE_FIELDS.get(state["Type"], set()), "state_fields:" + name)
        need(state["Type"] in ("Choice", "Succeed", "Fail") or "Next" in state or state.get("End") is True, "no_next:" + name)
        waiting += [state[key] for key in ("Next", "Default") if key in state] + [row["Next"] for row in state.get("Choices", []) + state.get("Catch", [])]
    need(seen == set(states), "unreachable:" + ",".join(sorted(set(states) - seen)))
    return definition


def run(definition, data, task, clock, name="run-1", limit=200):
    """(end state, output, visited states). `task(resource, parameters)` returns a result or raises TaskError."""
    check(definition)
    current, visited, context = definition["StartAt"], [], {"Execution": {"Id": "arn:execution:" + name, "Name": name}, "State": {}}
    for _ in range(limit):
        state = definition["States"][current]
        visited.append(current)
        context["State"] = {"Name": current, "EnteredTime": clock()}
        if state["Type"] in ("Succeed", "Fail"):
            return current, data, visited
        if state["Type"] == "Choice":
            current = next((row["Next"] for row in state["Choices"] if holds(row, data, context)), state.get("Default"))
            need(current is not None, "States.NoChoiceMatched")
            continue
        try:
            result = data
            if state["Type"] == "Pass":
                result = copy.deepcopy(state["Result"]) if "Result" in state else fill(state["Parameters"], data, context) if "Parameters" in state else data
            if state["Type"] == "Task":
                result = task(state["Resource"], fill(state.get("Parameters", {}), data, context))
                result = fill(state["ResultSelector"], result, context) if "ResultSelector" in state else result
            need(len(json.dumps(result, default=str)) <= 262144, "States.DataLimitExceeded")
        except TaskError as error:
            caught = next((row for row in state.get("Catch", []) if error.name in row["ErrorEquals"] or "States.ALL" in row["ErrorEquals"]), None)
            if caught is None:
                return "States.TaskFailed:" + error.name, data, visited
            data, current = store(caught, data, {"Error": error.name, "Cause": error.cause}), caught["Next"]
            continue
        data = data if state["Type"] == "Wait" else store(state, data, result)
        current = state["Next"]
    raise DefinitionError("no_end")
