import errno
import os
import socket
from pathlib import Path


def require(condition, name):
    if not condition:
        raise SystemExit(name)


def check():
    require(not os.environ, "inherited_environment_present")
    require(socket.if_nameindex() == [(1, "lo")], "non_loopback_interface")
    require(len(Path("/proc/net/route").read_text().splitlines()) == 1, "ipv4_route_present")
    require(not Path("/var/run/docker.sock").exists() and not Path("/run/codex-docker/docker.sock").exists(), "docker_socket")
    caps = next(line.split()[1] for line in Path("/proc/self/status").read_text().splitlines() if line.startswith("CapEff:"))
    require(int(caps, 16) == 0, "effective_capabilities")
    with socket.socket() as sock:
        sock.settimeout(1)
        require(sock.connect_ex(("192.0.2.1", 9)) in (errno.ENETUNREACH, errno.EHOSTUNREACH), "egress_not_denied")
    return {"network": "none", "interfaces": ["lo"], "ipv4_routes": 0, "external_socket": "denied",
            "inherited_environment_keys": 0, "effective_caps": 0, "docker_socket": "absent"}
