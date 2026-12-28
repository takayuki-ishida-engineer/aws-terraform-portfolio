#!/usr/bin/env bash
# Phase 04: tools of the operating system. Run as root in the Codex environment (Ubuntu 24.04 / Debian family), with internet access.
# It installs nothing into the repository and holds no secret. Everything with a fixed hash is fetched later by `p04.py supply`.
set -euo pipefail

need=()
have() { command -v "$1" >/dev/null 2>&1; }
[ -x /usr/bin/python3.12 ] || have python3.12 || need+=(python3.12)
have git || need+=(git)
have curl || need+=(curl)
have openssl || need+=(openssl)
have tar || need+=(tar)
[ -x /usr/bin/gpg ] && [ -x /usr/bin/gpgv ] || need+=(gnupg gpgv)
have node || need+=(nodejs)
java_ok() { "$1" -version 2>&1 | grep -Eq 'version "(2[1-9]|[3-9][0-9])' && [ -x "$(dirname "$1")/javac" ]; }
found=""
for candidate in "${JAVA_HOME:-/nonexistent}/bin/java" /usr/lib/jvm/*/bin/java; do
  if [ -x "$candidate" ] && java_ok "$candidate"; then found="$candidate"; break; fi
done
[ -n "$found" ] || need+=(openjdk-21-jdk-headless)

if [ "${#need[@]}" -gt 0 ]; then
  echo "installing: ${need[*]}"
  export DEBIAN_FRONTEND=noninteractive
  apt-get update -qq
  apt-get install -y -qq --no-install-recommends ca-certificates "${need[@]}"
fi

# The repository's scripts look for node on a fixed system path.
if [ ! -e /usr/bin/node ] && [ ! -e /usr/local/bin/node ]; then
  ln -s "$(command -v node)" /usr/local/bin/node
fi
echo "P04_SETUP_OK"
