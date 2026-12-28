# Serves the verified files of the supply phase to `curl` calls of the CI step bodies. It never opens a connection.
import json
import pathlib
import sys

table = json.loads(pathlib.Path(__file__).with_name("curl.json").read_text(encoding="utf-8"))
arguments, urls, output, index = sys.argv[1:], [], None, 0
while index < len(arguments):
    word = arguments[index]
    if word in ("--output", "-o"):
        index += 1
        output = arguments[index]
    elif word in ("--proto", "--connect-timeout", "--max-time", "--url", "--retry"):
        index += 1
        if word == "--url":
            urls.append(arguments[index])
    elif not word.startswith("-"):
        urls.append(word)
    index += 1
if len(urls) != 1 or urls[0] not in table or not pathlib.Path(table[urls[0]]).is_file():
    sys.stderr.write("P04_BLOCKED curl shim: not supplied: " + " ".join(urls) + "\n")
    raise SystemExit(22)
data = pathlib.Path(table[urls[0]]).read_bytes()
if output:
    pathlib.Path(output).write_bytes(data)
else:
    sys.stdout.buffer.write(data)
