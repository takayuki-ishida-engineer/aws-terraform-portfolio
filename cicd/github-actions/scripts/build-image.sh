#!/usr/bin/env bash
# Pre-implementation CI helper (pass 11, candidate; never run on this branch).
#
#   build-image.sh <app> <local-tag>
#
# Builds the image of one release unit from cicd/promotion/apps.json with only pinned
# inputs:
# - sample-api: context apps/sample-api; RUNTIME_IMAGE from cicd/tool-images.lock.json
#   (application_base_images.sample-api-runtime); BUILD_IMAGE and RDS_CA_BUNDLE_SHA256
#   from reviewed repository variables (APP_BUILD_IMAGE must be a digest reference;
#   RDS_CA_BUNDLE_SHA256 a 64-hex checksum of the AWS RDS bundle, not recorded here).
# - data-workloads (dbt): context images/dbt (images/dbt/build-contract.json). The dbt
#   project (data/dbt without the contract file and local artefacts) is copied to
#   images/dbt/project, the hash-locked wheels are downloaded to images/dbt/wheelhouse by
#   pip inside the pinned DBT_BASE_IMAGE, and the Dockerfile installs them with
#   --require-hashes --no-index under --network=none.
# Both build directories are build-time only and removed afterwards.
set -euo pipefail

app="${1:?app}"; tag="${2:?local tag}"
APPS=cicd/promotion/apps.json
LOCK=cicd/tool-images.lock.json
jq -e --arg a "${app}" '.apps[$a]' "${APPS}" > /dev/null || { echo "unknown app ${app}" >&2; exit 1; }
[[ "${tag}" =~ ^candidate:[0-9a-f]{40}$ ]] || { echo "local tag must be candidate:<commit>" >&2; exit 1; }

base_ref() {
  local name="$1" image digest
  image="$(jq -er --arg n "${name}" '.application_base_images[$n].image' "${LOCK}")"
  digest="$(jq -er --arg n "${name}" '.application_base_images[$n].digest' "${LOCK}")"
  [[ "${digest}" =~ ^sha256:[0-9a-f]{64}$ ]] || { echo "base image ${name} is not digest-pinned" >&2; exit 1; }
  printf '%s@%s\n' "${image}" "${digest}"
}

case "${app}" in
  sample-api)
    : "${APP_BUILD_IMAGE:?}" "${RDS_CA_BUNDLE_SHA256:?}"
    [[ "${APP_BUILD_IMAGE}" =~ ^[a-z0-9./-]+(:[A-Za-z0-9._-]+)?@sha256:[0-9a-f]{64}$ ]] || { echo "APP_BUILD_IMAGE must be a digest reference" >&2; exit 1; }
    [[ "${RDS_CA_BUNDLE_SHA256}" =~ ^[0-9a-f]{64}$ ]] || { echo "RDS_CA_BUNDLE_SHA256 must be a SHA-256 checksum" >&2; exit 1; }
    docker build --pull --platform linux/amd64 \
      --build-arg "BUILD_IMAGE=${APP_BUILD_IMAGE}" \
      --build-arg "RUNTIME_IMAGE=$(base_ref sample-api-runtime)" \
      --build-arg "RDS_CA_BUNDLE_SHA256=${RDS_CA_BUNDLE_SHA256}" \
      --tag "${tag}" apps/sample-api ;;
  data-workloads)
    base="$(base_ref dbt-base)"
    context=images/dbt
    rm -rf "${context}/project" "${context}/wheelhouse"
    trap 'rm -rf "${context}/project" "${context}/wheelhouse"' EXIT
    mkdir -p "${context}/project" "${context}/wheelhouse"
    # Copy the dbt project only (build-contract.json "project"): models and
    # dbt_project.yml; never profiles, targets, logs or the M2a contract file.
    tar -C data/dbt --exclude=m2a-artifact-contract.json --exclude=target --exclude=logs \
      --exclude=dbt_packages --exclude=profiles.yml -cf - . | tar -C "${context}/project" -xf -
    # Wheels by hash, inside the same interpreter image that installs them.
    docker run --rm --platform linux/amd64 --user "$(id -u):$(id -g)" -e HOME=/tmp \
      -v "${PWD}/${context}/requirements.lock:/lock/requirements.lock:ro" \
      -v "${PWD}/${context}/wheelhouse:/wheelhouse" "${base}" \
      python3 -m pip --isolated download --require-hashes --only-binary=:all: --no-deps \
        --dest /wheelhouse -r /lock/requirements.lock
    docker build --pull --platform linux/amd64 \
      --build-arg "DBT_BASE_IMAGE=${base}" \
      --tag "${tag}" "${context}" ;;
esac
