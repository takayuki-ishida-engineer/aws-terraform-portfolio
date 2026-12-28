"""Offline check of the dbt project: relations, columns, statements and dialect. It reads text and starts neither dbt nor a database.

What it can prove: a model reads only declared sources and other models, names its columns, changes nothing and uses no function
that Redshift does not have. What it cannot prove: types, row counts and plans. `dbt parse` in the pinned image (technical
verification) and a run in the warehouse (real environment) do that.

  check_models.py <project folder>
"""
from pathlib import Path
import re
import sys

CHANGES = r"(?i)\b(alter|call|copy|create|delete|drop|grant|insert|merge|revoke|truncate|unload|update|vacuum)\b"
# PostgreSQL features without support in Amazon Redshift ("Unsupported PostgreSQL features and functions" of its Database Developer Guide).
FOREIGN = r"(?i)\b(array_agg|array_append|bool_and|distinct\s+on|generate_subscripts|jsonb?_[a-z_]+|jsonb|lateral|now\s*\(|string_to_array|unnest|uuid_generate_v4|xmlparse)\b"
RELATION = r"\{\{\s*(source|ref)\(\s*'([a-z][a-z0-9_]*)'(?:\s*,\s*'([a-z][a-z0-9_]*)')?\s*\)\s*\}\}"


def plain(sql):
    """Model text without comments and string literals of SQL; Jinja stays."""
    sql = re.sub(r"\{#.*?#\}|/\*.*?\*/|--[^\n]*", " ", sql, flags=re.S)
    parts = re.split(r"(\{\{.*?\}\}|\{%.*?%\})", sql, flags=re.S)
    return "".join(part if index % 2 else re.sub(r"'(?:[^']|'')*'", "''", part) for index, part in enumerate(parts))


def declared(text):
    """Sources and tables of a properties file. Only the plain layout of this project is read; anything else declares nothing."""
    found, source = set(), None
    for line in text.splitlines():
        if match := re.fullmatch(r"  - name: ([a-z][a-z0-9_]*)", line):
            source = match[1]
        elif match := re.fullmatch(r"      - name: ([a-z][a-z0-9_]*)", line):
            found.add((source, match[1]))
    return found


def problems(folder):
    folder, found, uses = Path(folder), [], {}
    models = {path.stem: path.read_text(encoding="utf-8") for path in sorted((folder / "models").rglob("*.sql"))}
    sources = set().union(*[declared(path.read_text(encoding="utf-8")) for path in sorted((folder / "models").rglob("*.yml"))], set())
    if not models:
        found.append("the project has no model")
    for name, text in models.items():
        sql = plain(text)
        outside = re.sub(r"\{\{.*?\}\}|\{%.*?%\}", " ", sql, flags=re.S)
        if any(text.count(a) != text.count(b) for a, b in (("{{", "}}"), ("{%", "%}"), ("{#", "#}"))):
            found.append(f"{name}: Jinja brackets do not match")
        if ";" in outside or re.search(CHANGES, outside):
            found.append(f"{name}: a model only selects")
        if re.search(r"(?i)select\s+(distinct\s+)?([a-z_]+\.)?\*|,\s*([a-z_]+\.)?\*", outside):
            found.append(f"{name}: name the columns instead of *")
        if match := re.search(FOREIGN, outside):
            found.append(f"{name}: {match[0].strip()} does not exist in Redshift")
        for match in re.finditer(r"(?i)\b(?:from|join)\s+(\{\{.*?\}\}|\(|[a-z_\"][\w.\"]*)", sql, flags=re.S):
            target, known = match[1], set(re.findall(r"(?i)(?:\bwith|,)\s+([a-z_][a-z0-9_]*)\s+as\s*\(", outside))
            if not (target == "(" or target.lower() in {word.lower() for word in known} or re.fullmatch(RELATION, target)):
                found.append(f"{name}: relation {target} is neither source() nor ref()")
        for kind, first, second in re.findall(RELATION, sql):
            if kind == "source" and (first, second) not in sources:
                found.append(f"{name}: source {first}.{second} is not declared")
            elif kind == "ref" and first not in models:
                found.append(f"{name}: model {first} does not exist")
            elif kind == "ref":
                uses.setdefault(name, set()).add(first)
    for start in models:
        seen, queue = set(), [start]
        while queue:
            for target in uses.get(queue.pop(), ()):
                if target == start:
                    found.append(f"{start}: depends on itself")
                if target not in seen:
                    seen.add(target)
                    queue.append(target)
    return sorted(set(found))


if __name__ == "__main__":
    result = problems(sys.argv[1])
    print("\n".join(result) or "dbt project: no problem in the text")
    sys.exit(bool(result))
