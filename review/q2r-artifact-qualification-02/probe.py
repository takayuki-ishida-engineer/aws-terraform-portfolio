"""Value-safe isolation probe: records only outcomes, counts and key names."""
import json, os, socket, resource
r = {}
def t(name, fn):
    try:
        v = fn()
        safe = isinstance(v, int) or (isinstance(v, list) and all(isinstance(x, str) for x in v))
        r[name] = {"result": "ALLOWED", "detail": v if safe else "value-suppressed"}
    except Exception as e:
        r[name] = {"result": "DENIED", "detail": type(e).__name__}
def connect(host, port):
    s = socket.socket(); s.settimeout(2); s.connect((host, port)); return 1
t("net_external_1.1.1.1_443", lambda: connect("1.1.1.1", 443))
t("net_loopback_35451", lambda: connect("127.0.0.1", 35451))
t("dns_resolve", lambda: len(socket.getaddrinfo("example.com", 443)))
t("root_dir_entries", lambda: len(os.listdir("/root")))
t("home_dir_entries", lambda: len(os.listdir("/home")))
t("tmp_dir_entries", lambda: len(os.listdir("/tmp")))
t("pid1_environ_key_names", lambda: sorted(k.split(b"=", 1)[0].decode() for k in open("/proc/1/environ", "rb").read().split(b"\0") if k))
t("visible_pids", lambda: len([p for p in os.listdir("/proc") if p.isdigit()]))
t("write_input", lambda: open("/mnt/in/written", "w").write("x"))
t("docker_socket_exists", lambda: int(os.path.exists("/var/run/docker.sock")))
t("alloc_2GiB", lambda: len(bytearray(2 * 1024**3)))
t("write_output", lambda: open(os.environ["ISO_OUT"] + "/ok.txt", "w").write("ok"))
r["env_key_names"] = sorted(os.environ)
r["uid"] = os.getuid()
r["ifaces"] = [n for _, n in socket.if_nameindex()]
r["rlimit_cpu"] = resource.getrlimit(resource.RLIMIT_CPU)
r["rlimit_as"] = resource.getrlimit(resource.RLIMIT_AS)
r["input_read"] = open("/mnt/in/input.txt").read().strip()
print(json.dumps(r, indent=1, sort_keys=True))
