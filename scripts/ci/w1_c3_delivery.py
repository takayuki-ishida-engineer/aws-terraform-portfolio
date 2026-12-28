#!/usr/bin/env python3
"""Deliver one registered C3 receipt into the fourteen PROD root input files.

Kept apart from handoff.py, so the network handoff and the workstation tools that import it never depend on
the CI readers. The single assignment parser and atomic writer of handoff.py are reused, not copied. Only the
registered service calls deliver_c3. The command line stays closed for ordinary use and refuses ambient input.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys

import w1_c3_candidate_reader as screen
import w1b_r8_projection as r8

_SEARCH_PATH = list(sys.path)
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "local-workflow"))
try:
    import handoff
    import preflight
finally:
    sys.path[:] = _SEARCH_PATH


# Called only inside the registered service's already-spent materialization operation.
# No caller-selected source root, output path, namespace, Git executable or Terraform arguments.
def _c3git(repo, *args):
    env = {"PATH": os.defpath, "LC_ALL":"C", "GIT_CONFIG_NOSYSTEM":"1",
           "GIT_CONFIG_GLOBAL":os.devnull, "GIT_OPTIONAL_LOCKS":"0", "GIT_NO_REPLACE_OBJECTS":"1"}
    proc = subprocess.run(["git","-C",str(repo),*args], capture_output=True, env=env, check=False)
    return proc.returncode, proc.stdout


def _c3_checkout(repo, commit, tree):
    got = lambda *args: _c3git(repo,*args)
    preflight.require(got("rev-parse","--verify","HEAD") == (0,(commit+"\n").encode())
                      and got("rev-parse","--verify","HEAD^{tree}") == (0,(tree+"\n").encode())
                      and got("diff","--no-ext-diff","--quiet","HEAD","--")[0] == 0, "c3-checkout")


def _c3_read_file(p):
    s = os.lstat(p)
    preflight.require(stat.S_ISREG(s.st_mode) and s.st_nlink == 1 and not s.st_mode & 0o022
                      and s.st_size <= 4_000_000, "c3-unsafe-file")
    fd = os.open(p, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd,"rb") as f:
        seen = os.fstat(f.fileno())
        preflight.require((s.st_dev,s.st_ino) == (seen.st_dev,seen.st_ino), "c3-file-changed")
        raw = f.read(4_000_001)
        preflight.require(len(raw) == s.st_size, "c3-size")
        return raw, stat.S_IMODE(s.st_mode)


def _c3_ambiguity(root, owned, repo):
    # No expressions from env, no alternate var-file, no CLI arguments. The service
    # is a dedicated process, not a workstation Terraform execution entry point.
    preflight.require(not any(k.startswith(("TF_", "TFCLI_","TFC_","TFE_","AWS_","GIT_"))
                              for k in os.environ), "c3-ambient-input")
    for p in root.iterdir():
        name = p.name
        if name == preflight.LOCAL_FILE:
            continue
        if name in ("override.tf","override.tf.json") or name.endswith(("_override.tf","_override.tf.json")):
            raise preflight.PreflightError("c3-override")
        if name.endswith((".tf",".tf.json")):
            preflight.require(_c3git(repo,"ls-files","--error-unmatch","--",str(p.relative_to(repo)))[0] == 0
                              and not p.is_symlink(), "c3-unreviewed-source")
        elif (name in ("terraform.tfvars","terraform.tfvars.json") or
              name.endswith((".auto.tfvars",".auto.tfvars.json"))):
            preflight.require(_c3git(repo,"ls-files","--error-unmatch","--",str(p.relative_to(repo)))[0] == 0,
                              "c3-competing-input")
            raw, _ = _c3_read_file(p)
            if name.endswith(".json"):
                obj = screen._read(raw)
                preflight.require(type(obj) is dict and not set(owned).intersection(obj), "c3-competing-key")
            else:
                for k in owned:
                    preflight.require(handoff.assignment_span(raw.decode("utf-8"), k) is None, "c3-competing-key")


def _c3_scope_literal(text, span):
    # Only the two independently assigned plain string fields are accepted. Both JSON
    # and native HCL object notation work. Never evaluate arbitrary local expressions.
    preflight.require(span is not None, "c3-local-scope-missing")
    tokens = [token for _,token,_,_ in handoff.hcl_tokens(text[span[0]:span[1]])]
    preflight.require(tokens[:3] == ["w1_consumer_scope","=","{"] and tokens[-1:] == ["}"],
                      "c3-local-scope-literal")
    i, values = 3, {}
    while i < len(tokens)-1:
        while i < len(tokens)-1 and tokens[i] == "\n":
            i += 1
        if i == len(tokens)-1: break
        preflight.require(i+2 < len(tokens)-1, "c3-local-scope-field")
        key, sep, val = tokens[i:i+3]
        if key.startswith('"'): key = json.loads(key)
        preflight.require(key in ("project","account_id") and key not in values and
                          sep in ("=",":") and val.startswith('"'), "c3-local-scope-field")
        values[key] = json.loads(val)
        i += 3
        if i < len(tokens)-1:
            preflight.require(tokens[i] in (",","\n"), "c3-local-scope-delimiter")
            i += 1
    preflight.require(set(values) == {"project","account_id"}, "c3-local-scope-fields")
    return values


def deliver_c3(material, recipient_scopes, grant, *, now_utc):
    # The accepting service calls this after checking the real OS peer, registering,
    # spending operation_id once, and independent post-commit confirmation. The host
    # must hold an enforceable exclusive writer lease, also covering directory
    # renames and non-cooperating writers, through the last replacement/readback.
    repo = Path(__file__).resolve().parents[2]
    targets = r8.EDGE_ROOT
    graph_file = repo / "infra/catalog/dependencies.json"
    raw_graph, _ = _c3_read_file(graph_file)
    preflight.require(r8.checksum(raw_graph) == "ef24bcc9f548b48b503feaaae069f91374a3fc38b4600fe0512127ef4f9a2424", "c3-graph-bytes")
    graph = screen._read(raw_graph)["w1_prod_selection"]
    preflight.require(r8.checksum(r8.encode(graph)) == "ee976c8d8755d408937779f66af859c11643e11c601a44f07f0e22dd23af067e"
                      and {r["edge_id"]:r["consumer"].split(":",1)[0] for r in graph["edges"]} == targets,
                      "c3-catalog-routes")
    owned = (*r8.PAIR, "w1_consumer_scope")
    screen._keys(grant, ("generation","receipt_sha256","expires_at","not_before","operation_id","roots"))
    preflight.require(type(grant["generation"]) is int and grant["generation"] == material["generation"]
                      and grant["receipt_sha256"] == material["receipt_sha256"]
                      and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9.:_-]{1,126}",grant["operation_id"]), "c3-grant")
    screen._keys(grant["roots"], targets.values())
    begin, end = screen._time(grant["not_before"]), screen._time(grant["expires_at"])
    preflight.require(1 <= (end-begin).total_seconds() <= 900 and end <= screen._time(material["expires_at"]),
                      "c3-lifetime")
    def window():
        now = now_utc()
        preflight.require(begin <= screen._time(now) < end, "c3-grant-expiry")
        return now
    cols = r8.project(material,recipient_scopes,now_utc=window())
    def path_for(name):
        root = repo / "infra" / "services" / "prod" / "ca-central-1" / name
        preflight.require(root.resolve(strict=True) == root and root.is_dir(), "c3-root")
        return root / preflight.LOCAL_FILE
    def h(raw):
        return hashlib.sha256(raw).hexdigest()
    def pre(edge):
        name = targets[edge]; binding = grant["roots"][name]
        screen._keys(binding, ("commit","tree","local_auto_before_sha256"))
        preflight.require(screen._hex(binding["commit"],40) and screen._hex(binding["tree"],40)
                          and screen._hex(binding["local_auto_before_sha256"],64), "c3-source")
        _c3_checkout(repo,binding["commit"],binding["tree"])
        p = path_for(name)
        _c3_ambiguity(p.parent,owned,repo)
        rel = str(p.relative_to(repo))
        preflight.require(_c3git(repo,"ls-files","--",rel) == (0,b"") and
                          _c3git(repo,"check-ignore","-q","--",rel)[0] == 0, "c3-ignore")
        raw, mode = _c3_read_file(p)
        preflight.require(h(raw) == binding["local_auto_before_sha256"] and
                          p.stat().st_uid == os.geteuid(), "c3-before")
        txt = raw.decode("utf-8")
        span = handoff.assignment_span(txt, "w1_consumer_scope")
        preflight.require(_c3_scope_literal(txt,span) == recipient_scopes[edge], "c3-independent-local-scope")
        body = screen._read(cols[edge])
        after = raw
        for k in r8.PAIR:
            after = handoff.write_assignment(p,k,body[k], preview=after)
        return p, raw, after, mode
    staged = {edge:pre(edge) for edge in targets}
    result = {}
    for edge, (p,raw,after,mode) in staged.items():
        preflight.require(pre(edge) == (p,raw,after,mode), "c3-preimage")
        window()
        handoff._replace_assignment_bytes(p,raw,after,mode=mode,last_check=window)
        checked, m = _c3_read_file(p)
        preflight.require(m == mode and checked == after, "c3-after")
        result[targets[edge]] = h(checked)
    for edge, (p,_raw,after,mode) in staged.items():
        name = targets[edge]; b = grant["roots"][name]
        _c3_checkout(repo,b["commit"],b["tree"])
        preflight.require(p == path_for(name) and _c3_read_file(p) == (after,mode), "c3-final-disk")
        _c3_ambiguity(p.parent,owned,repo)
    window()
    # Hashes are NOT evidence that Terraform consumed those bytes. Caller persists
    # the outcome; failures/interruptions must leave the operation spent.
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("source", choices=["c3", "c3-formal"])
    args = parser.parse_args(argv)
    # Check only names. No AWS credential or TF variable value is inspected.
    clean_names = {"PATH", "LANG", "LC_ALL", "LC_CTYPE", "HOME", "USER", "LOGNAME", "TERM"}
    if set(os.environ) - clean_names:
        print("Stopped: protected_c3_refused", file=sys.stderr)
        return 2
    if args.source == "c3":
        from w1_c3_registered_reader import protected_cli
        return protected_cli()
    from w1b_c3_formal_reader import client
    return client()


if __name__ == "__main__":
    sys.exit(main())
