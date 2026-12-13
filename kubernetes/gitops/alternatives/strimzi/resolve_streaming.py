"""Inactive projection of existing route and selection contracts, without I/O."""

import re


def _require(ok, field):
    if not ok:
        raise ValueError(field)


def _shape(value, fields, field):
    _require(type(value) is dict and value.keys() == set(fields.split()), field)


def _matches(value, pattern):
    return type(value) is str and re.fullmatch(pattern, value) is not None


def _label(value, limit=63):
    return _matches(value, r"[a-z0-9]([-a-z0-9]*[a-z0-9])?") and len(value) <= limit


def _names(items, field):
    _require(type(items) is list and all(_label(item) for item in items), field)
    _require(len(items) == len(set(items)), field)
    return set(items)


def _positive(value, limit):
    return type(value) is int and 1 <= value <= limit


def _ordered(mapping):
    return {key: mapping[key] for key in sorted(mapping)}


def _backend(selection, scope):
    _shape(scope, "project environment partition account_id region", "scope")
    project = scope["project"]
    _require(
        _matches(project, r"[a-z]([a-z0-9-]{0,8}[a-z0-9])?")
        and not any(word in project for word in ("aws", "amazon", "cognito"))
        and scope["environment"] in ("dev", "stg", "prod")
        and scope["partition"] == "aws" and scope["region"] == "ca-central-1"
        and _matches(scope["account_id"], r"[0-9]{12}"), "scope",
    )
    _shape(selection, "interface_version environment or and optional sha256", "selection")
    _require(type(selection["interface_version"]) is int and selection["interface_version"] == 1
             and selection["environment"] == scope["environment"]
             and _matches(selection["sha256"], r"[0-9a-f]{64}"), "selection metadata")
    for section, expected in (("or", str), ("and", bool), ("optional", bool)):
        values = selection[section]
        _require(type(values) is dict and all(
            type(key) is str and type(value) is expected for key, value in values.items()
        ), "selection sections")
    backend = selection["or"].get("event_streaming")
    _require(backend in ("amazon_msk", "self_managed_kafka"), "event_streaming")
    return backend


def _routes(contract):
    routes = {}
    topics = set()
    _require(type(contract["routes"]) is list, "routes")
    for route in contract["routes"]:
        _shape(route, "id topics requires_connect requires_flink replay_source_ref", "route")
        key = route["id"]
        _require(_label(key, 24) and key not in routes, "route id")
        _require(type(route["requires_connect"]) is bool and type(route["requires_flink"]) is bool,
                 "route capabilities")
        ref = route["replay_source_ref"]
        _require(_matches(ref, r"[A-Za-z0-9][A-Za-z0-9._/-]{0,254}")
                 and ".." not in ref and "//" not in ref and "." not in ref.split("/")
                 and not ref.endswith("/"), "replay source")
        names = _names(route["topics"], "route topics")
        _require(names, "empty route topics")
        topics.update(names)
        routes[key] = route
    _require(contract["topics"].keys() == topics, "topic coverage")
    for spec in contract["topics"].values():
        _shape(spec, "partitions retention_ms cleanup_policy", "topic")
        _require(_positive(spec["partitions"], 2147483647)
                 and _positive(spec["retention_ms"], 9223372036854775807)
                 and spec["cleanup_policy"] in ("delete", "compact", "compact,delete"), "topic settings")
    return _ordered(routes)


def _repository(path):
    return _matches(path, r"[a-z0-9]+(?:[._-][a-z0-9]+)*(?:/[a-z0-9]+(?:[._-][a-z0-9]+)*)*") and len(path) <= 256


def _image(ref, host):
    _require(type(ref) is str and ref.startswith(host + "/"), "image registry")
    path, _, digest = ref[len(host) + 1:].partition("@sha256:")
    _require(_repository(path) and _matches(digest, r"[0-9a-f]{64}"), "image digest")


def _infrastructure(contract, host, connect_ids, enabled):
    storage, images, connects = contract["storage"], contract["images"], contract["connects"]
    if not enabled:
        _require(storage is None and images is None and not connects, "unexpected Strimzi inputs")
        return
    if storage is not None:
        _shape(storage, "storage_class storage_size", "storage")
        _require(_label(storage["storage_class"])
                 and _matches(storage["storage_size"], r"[1-9][0-9]*Gi"), "storage settings")
    if images is not None:
        _shape(images, "operator_registry operator_repository broker rack_init topic_operator user_operator",
               "images")
        _require(images["operator_registry"] == host and _repository(images["operator_repository"]),
                 "operator mirror")
        for image in ("broker", "rack_init", "topic_operator", "user_operator"):
            _image(images[image], host)
    _require(connects.keys() == connect_ids, "Connect route coverage")
    for spec in connects.values():
        _shape(spec, "image status_partitions offset_partitions internal_retention_ms", "Connect")
        if spec["image"] is not None:
            _image(spec["image"], host)
        _require(_positive(spec["status_partitions"], 2147483647)
                 and _positive(spec["offset_partitions"], 2147483647)
                 and _positive(spec["internal_retention_ms"], 9223372036854775807), "Connect settings")


def _acls(read, write, groups, transactions):
    grants = {}
    for kind, names, operations in (
        ("topic", read, ("Read", "Describe")),
        ("topic", write, ("Write", "Describe")),
        ("group", groups, ("Read",)),
        ("transactionalId", transactions, ("Write", "Describe")),
    ):
        for name in names:
            grants.setdefault((kind, name), set()).update(operations)
    return [
        {"type": "allow", "resource": {"type": kind, "name": name, "patternType": "literal"},
         "host": "*", "operations": sorted(operations)}
        for (kind, name), operations in sorted(grants.items())
    ]


def _clients(contract, routes):
    users, peers = {}, {}
    groups, transactions = set(), set()
    _require(contract["clients"].keys() == contract["client_peers"].keys(), "client peer coverage")
    for name, client in contract["clients"].items():
        _require(_label(name), "client name")
        _shape(client, "purpose route_id read_topics write_topics consumer_groups transactional_ids", "client")
        key = client["route_id"]
        _require(_label(key, 24) and key in routes, "client route")
        read, write, owned, tx = (
            _names(client[field], field)
            for field in ("read_topics", "write_topics", "consumer_groups", "transactional_ids")
        )
        _require((read | write) <= set(routes[key]["topics"]), "client topics")
        purpose = client["purpose"]
        _require(
            (purpose == "producer" and write and not read and not owned)
            or (purpose == "consumer" and read and owned and not write and not tx)
            or (purpose == "flink" and routes[key]["requires_flink"] and (read or write)
                and bool(owned) == bool(read) and (not tx or write)), "client purpose",
        )
        _require(groups.isdisjoint(owned) and transactions.isdisjoint(tx), "exclusive client IDs")
        groups.update(owned)
        transactions.update(tx)
        users[name] = _acls(read, write, owned, tx)
        peer = contract["client_peers"][name]
        _shape(peer, "namespace workload_label", "peer")
        namespace, label = peer["namespace"], peer["workload_label"]
        _require(_label(namespace) and _label(label) and namespace not in (
            "default", "kube-system", "kube-public", "kube-node-lease"
        ), "peer identity")
        peers[name] = (namespace, label)
    _require(len(peers) == len(set(peers.values())), "duplicate peer")
    return users, peers, groups | transactions


def _connect(route_id, project, spec, route, topics, users, peers, reserved):
    name = f"{project}-kafka-connect-{route_id}"
    user = name + "-user"
    connector = name + "-sink"
    worker, sink = name + "-workers", "connect-" + connector
    config, status, offset = name + "-configs", name + "-status", name + "-offsets"
    internal = {config, status, offset}
    generated = {name, user, connector, worker, sink} | internal
    _require(all(_label(item) for item in generated), "Connect name length")
    _require(generated.isdisjoint(reserved) and generated.isdisjoint(topics)
             and generated.isdisjoint(users) and ("kafka", name) not in peers.values(),
             "Connect identity collision")
    reserved.update(generated)
    for topic, count in ((config, 1), (status, spec["status_partitions"]), (offset, spec["offset_partitions"])):
        topics[topic] = {"partitions": count, "retention_ms": spec["internal_retention_ms"],
                         "cleanup_policy": "compact"}
    inputs = sorted(route["topics"])
    users[user] = _acls(internal.union(inputs), internal, {worker, sink}, set())
    peers[user] = ("kafka", name)
    return {
        "name": name, "user_name": user, "group_id": worker, "connector_name": connector,
        "sink_group_id": sink, "config_topic": config, "status_topic": status, "offset_topic": offset,
        "image": spec["image"], "sink_topics": inputs, "status": "BLOCKED_PLUGIN_IDENTITY_PENDING",
    }


def _inputs(project, bootstrap, contract, topics, users, peers, connects):
    storage, images = contract["storage"], contract["images"]
    return {
        "strimzi/operator-values.template.yaml": {
            "strimzi_private_registry": images["operator_registry"] if images else None,
            "strimzi_private_repository": images["operator_repository"] if images else None,
        },
        "strimzi/kafka.template.yaml": {
            "project": project,
            "kafka_client_peers_json": peers,
            "kafka_storage_class": storage["storage_class"] if storage else None,
            "kafka_storage_size": storage["storage_size"] if storage else None,
            **{f"kafka_{key}_image": images[key] if images else None
               for key in ("broker", "rack_init", "topic_operator", "user_operator")},
        },
        "strimzi/topic.template.yaml": {
            name: {"project": project, "kafka_topic_resource_name": name, "kafka_topic_name": name,
                   "kafka_topic_partitions": spec["partitions"], "kafka_topic_retention_ms": spec["retention_ms"],
                   "kafka_topic_cleanup_policy": spec["cleanup_policy"]}
            for name, spec in topics.items()
        },
        "strimzi/user.template.yaml": {
            name: {"project": project, "kafka_user_name": name, "kafka_user_acls_json": rules}
            for name, rules in users.items()
        },
        "strimzi/connect.template.yaml": {
            key: {"project": project, "kafka_bootstrap_servers": bootstrap,
                  **{f"kafka_connect_{field}": spec[field] for field in (
                      "name", "image", "group_id", "config_topic", "status_topic", "offset_topic", "user_name"
                  )}}
            for key, spec in connects.items()
        },
        "strimzi/connector.template.yaml": {
            key: {"kafka_connect_name": spec["name"], "kafka_connector_name": spec["connector_name"]}
            for key, spec in connects.items()
        },
    }


def resolve_streaming(*, selection, scope, route_contract):
    """Return non-secret candidate metadata. B10 owns provenance and independent V2 trust."""
    backend = _backend(selection, scope)
    contract = route_contract
    _shape(contract, "scope route_catalog_sha256 routes topics clients client_peers storage images connects",
           "route contract")
    _require(type(contract["scope"]) is dict and contract["scope"] == scope, "route scope")
    _require(_matches(contract["route_catalog_sha256"], r"[0-9a-f]{64}"), "route digest")
    for field in ("topics", "clients", "client_peers", "connects"):
        _require(type(contract[field]) is dict, field)
    routes = _routes(contract)
    required = bool(routes)
    msk = required and backend == "amazon_msk"
    strimzi = required and backend == "self_managed_kafka"
    connect_ids = {key for key, route in routes.items() if route["requires_connect"]}
    flink = any(route["requires_flink"] for route in routes.values())
    host = scope["account_id"] + ".dkr.ecr.ca-central-1.amazonaws.com"
    _infrastructure(contract, host, connect_ids, strimzi)
    users, pairs, reserved = _clients(contract, routes)
    binding = None
    topics, connects, inputs = {}, {}, {}
    peers = []
    blockers = {
        "KAFKA_RC_PROVENANCE_PENDING",
        "B08_ENCRYPTED_STORAGE_AZ_CAPACITY_PENDING",
        "B09_SELECTION_ROUTE_PROJECTION_PENDING",
        "B10_STREAM_REF_BACKEND_PENDING",
        "B10_TRUSTED_HANDOFF_PENDING",
        "B11_CRD_RBAC_PIN_NETWORK_PENDING",
        "B11_KAFKA_MTLS_CUSTODY_PENDING",
        "B11_CONNECT_PLUGIN_IDENTITY_PENDING",
        "B11_FLINK_CONNECTIVITY_ARTIFACT_PENDING",
        "B11_REPLAY_RECOVERY_PENDING",
        "B12_TEST_SOURCE_PENDING",
        "RUNTIME_UNVERIFIED",
    } if strimzi else {"B09_SELECTION_ROUTE_PROJECTION_PENDING", "B10_TRUSTED_HANDOFF_PENDING",
                       "B12_TEST_SOURCE_PENDING", "RUNTIME_UNVERIFIED"}
    if flink:
        blockers.add("BLOCKED_FLINK_PRIVATE_MTLS_ARTIFACT_PENDING")
    if required:
        binding = {"backend": backend, "topics": sorted(contract["topics"]), "status": "NOT_READY"}
    if msk:
        binding.update(authentication="aws_msk_iam", msk_cluster_arn=None, bootstrap_servers=None)
    if strimzi:
        project = scope["project"]
        cluster = project + "-kafka"
        bootstrap = cluster + "-kafka-bootstrap.kafka.svc.cluster.local:9093"
        binding.update(authentication="mtls", namespace="kafka", cluster_name=cluster,
                       expected_bootstrap_servers=bootstrap)
        topics = {name: _ordered(spec) for name, spec in contract["topics"].items()}
        for key in sorted(connect_ids):
            connects[key] = _connect(key, project, contract["connects"][key], routes[key],
                                     topics, users, pairs, reserved)
        _require(pairs, "missing approved peers")
        peers = [
            {"namespaceSelector": {"matchLabels": {"kubernetes.io/metadata.name": namespace}},
             "podSelector": {"matchLabels": {"portfolio.kafka/client": label}}}
            for namespace, label in _ordered(pairs).values()
        ]
        topics = {name: {**spec, "replicas": 3, "min_insync_replicas": 2}
                  for name, spec in _ordered(topics).items()}
        users = _ordered(users)
        inputs = _inputs(project, bootstrap, contract, topics, users, peers, connects)
    return {
        "schema_version": 1, "scope": _ordered(scope), "selection_sha256": selection["sha256"],
        "route_catalog_sha256": contract["route_catalog_sha256"], "backend": backend,
        "streaming_required": required, "msk_cluster_required": msk,
        "msk_connect_required": msk and bool(connect_ids), "strimzi_required": strimzi,
        "kafka_connect_required": strimzi and bool(connect_ids), "flink_required": flink,
        "candidate_stream_binding": binding, "topic_candidates": topics,
        "user_candidates": users if strimzi else {}, "client_peers": peers,
        "connect_candidates": connects, "template_inputs": inputs,
        "blockers": sorted(blockers), "activation_permitted": False,
    }
