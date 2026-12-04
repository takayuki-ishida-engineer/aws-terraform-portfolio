"""EMR Spark batch source for a reviewed warehouse schema and separate output prefix."""

import argparse
import hashlib
import json
from pathlib import Path
import re


def read_contract(raw, expected_sha256):
    if hashlib.sha256(raw).hexdigest() != expected_sha256:
        raise ValueError("unreviewed Spark job contract")
    cfg = json.loads(raw)
    if not isinstance(cfg, dict) or cfg.keys() != {"source", "destination", "columns"}:
        raise ValueError("exact source, destination and schema are required")
    source, destination = cfg["source"], cfg["destination"]
    for uri in (source, destination):
        if not isinstance(uri, str) or not re.fullmatch(
            r"s3://[a-z0-9][a-z0-9-]{1,61}[a-z0-9](?:/[A-Za-z0-9_-]+)+/?", uri
        ):
            raise ValueError("use an explicit S3 bucket and prefix")
    source, destination = source.rstrip("/") + "/", destination.rstrip("/") + "/"
    if source.startswith(destination) or destination.startswith(source):
        raise ValueError("input and output prefixes must be disjoint")
    if not isinstance(cfg["columns"], list) or not cfg["columns"]:
        raise ValueError("explicit schema is required")
    seen = set()
    for item in cfg["columns"]:
        if (not isinstance(item, dict) or item.keys() != {"name", "type", "nullable"}
                or not isinstance(item["name"], str) or not re.fullmatch(r"[a-z][a-z0-9_]*", item["name"])
                or not isinstance(item["type"], str) or not item["type"]
                or type(item["nullable"]) is not bool or item["name"] in seen):
            raise ValueError("invalid or repeated column contract")
        seen.add(item["name"])
    return cfg


def run_batch(session, cfg):
    from functools import reduce
    from operator import or_
    from pyspark.sql import functions as f

    dataset = session.read.parquet(cfg["source"])
    expected = [(item["name"], item["type"]) for item in cfg["columns"]]
    if [(field.name, field.dataType.simpleString()) for field in dataset.schema] != expected:
        raise ValueError("schema drift in Spark source")
    required = [f.col(item["name"]).isNull() for item in cfg["columns"] if not item["nullable"]]
    # Keep the checked snapshot when both a NULL check and the write require actions.
    if required:
        dataset.persist()
    try:
        if required and dataset.filter(reduce(or_, required)).take(1):
            raise ValueError("required field is null")
        dataset.write.mode("errorifexists").parquet(cfg["destination"])
    finally:
        if required:
            dataset.unpersist()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--contract", type=Path, required=True)
    parser.add_argument("--reviewed-sha256", required=True)
    args = parser.parse_args()
    contract = read_contract(args.contract.read_bytes(), args.reviewed_sha256)
    from pyspark.sql import SparkSession

    spark = SparkSession.builder.appName("a3-warehouse-schema-check").getOrCreate()
    try:
        run_batch(spark, contract)
    finally:
        spark.stop()
