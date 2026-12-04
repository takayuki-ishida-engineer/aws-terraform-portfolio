"""X05 route intent for the protected-network draft, with no backend access."""
from ipaddress import IPv4Network
import re


def route_intent(*, enabled, firewall_ready, paths, deployment_principal, current_principal):
    if type(enabled) is not bool:
        raise ValueError("protected-network-selection")
    if not enabled:
        if paths or firewall_ready:
            raise ValueError("baseline-cannot-have-protected-writes")
        return {"status": "BASELINE", "phases": ["network:base", "network:ready"], "routes": []}
    if not firewall_ready:
        return {"status": "BLOCKED", "phase": "network-protection:firewall", "reason": "firewall-readiness"}
    if not isinstance(deployment_principal, str) or not re.fullmatch(r"arn:aws:iam::[0-9]{12}:role/[\w+=,.@/-]+",
                                                                   deployment_principal):
        raise ValueError("deployment-principal-shape")
    if current_principal != deployment_principal:
        raise ValueError("single-network-writer")
    if not isinstance(paths, dict) or not paths or set(paths) != set(firewall_ready):
        raise ValueError("exact-selected-az-coverage")
    routes = []
    tables = set()
    subnets = set()
    for az_id, row in sorted(paths.items()):
        if not re.fullmatch(r"[a-z]+[0-9]+-az[0-9]+", az_id):
            raise ValueError("use-az-id")
        if set(row) != {"protected_route_table", "return_route_table", "subnet_cidr"}:
            raise ValueError("route-input-fields")
        endpoint = firewall_ready[az_id]
        if not re.fullmatch(r"vpce-(?:[0-9a-f]{8}|[0-9a-f]{17})", endpoint):
            raise ValueError("firewall-endpoint-required")
        outgoing, incoming = row["protected_route_table"], row["return_route_table"]
        for table in (outgoing, incoming):
            if not re.fullmatch(r"rtb-(?:[0-9a-f]{8}|[0-9a-f]{17})", table) or table in tables:
                raise ValueError("unique-route-table-per-direction")
            tables.add(table)
        subnet = IPv4Network(row["subnet_cidr"])
        if subnet.prefixlen == 0 or any(subnet.overlaps(old) for old in subnets):
            raise ValueError("overlapping-protected-subnet")
        subnets.add(subnet)
        routes.extend([{"az_id": az_id, "route_table": outgoing, "destination": "0.0.0.0/0", "target": endpoint},
                       {"az_id": az_id, "route_table": incoming, "destination": str(subnet), "target": endpoint}])
    return {"status": "DRAFT_INTENT", "phase": "network:protected-routes", "routes": routes}
