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
# - data-workloads: use images/dbt as the source of the build contract.
#   Stage only approved files in a private context. An independent input
#   manifest and its reviewed pin must exist before preparing the image.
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
    contract=images/dbt/build-contract.json
    manifest=images/dbt/approved-inputs.json
    for dir in images images/dbt data data/dbt data/dbt/models; do
      [[ -d "$dir" && ! -L "$dir" ]] || exit 1
    done
    [[ -f "$contract" && ! -L "$contract" && -f "$manifest" && ! -L "$manifest" ]] || {
      echo "dbt input approval missing" >&2; exit 1;
    }
    [[ "$(jq -er '.input_manifest.path' "$contract")" == "$manifest" ]] || exit 1
    pin="$(jq -er '.input_manifest.sha256 | strings' "$contract")"
    [[ "$pin" =~ ^[0-9a-f]{64}$ ]] || exit 1
    [[ "$(sha256sum < "$manifest")" == "$pin  -" ]] || exit 1
    [[ "$(jq -er '.base_image' "$manifest")" == "$base" ]] || exit 1
    [[ "$(jq -er '.platform' "$manifest")" == linux/amd64 ]] || exit 1
    expected="$(jq -er '.application_base_images["dbt-base"] | .image + ":" + .tag + "@" + .digest' "$LOCK")"
    [[ "$(jq -er '.base_image.reference' "$contract")" == "$expected" ]] || exit 1
    context="$(mktemp -d /tmp/dbt-build.XXXXXXXX)"
    trap 'rm -rf -- "$context"' EXIT
    mkdir -p "$context/project/models" "$context/wheelhouse"
    stage_input() {
      local source="$1" target="$2" approved
      [[ -f "$source" && ! -L "$source" ]] || exit 1
      approved="$(jq -er --arg path "$target" '.files[$path] | strings' "$manifest")"
      [[ "$approved" =~ ^[0-9a-f]{64}$ ]] || exit 1
      cp -- "$source" "$context/$target"
      [[ "$(sha256sum < "$context/$target")" == "$approved  -" ]] || exit 1
    }
    stage_input images/dbt/Dockerfile Dockerfile
    stage_input images/dbt/requirements.lock requirements.lock
    stage_input data/dbt/dbt_project.yml project/dbt_project.yml
    stage_input data/dbt/models/sources.yml project/models/sources.yml
    stage_input data/dbt/models/warehouse_projection.sql project/models/warehouse_projection.sql
    # Wheels by hash, inside the same interpreter image that installs them.
    docker run --rm --platform linux/amd64 --user "$(id -u):$(id -g)" -e HOME=/tmp \
      -v "${context}/requirements.lock:/lock/requirements.lock:ro" \
      -v "${context}/wheelhouse:/wheelhouse" "${base}" \
      python3 -m pip --isolated download --require-hashes --only-binary=:all: --no-deps \
        --dest /wheelhouse -r /lock/requirements.lock
    reviewed="$(python3 -I scripts/supply-chain/check_image_inputs.py "$context" "$manifest" "$pin")"
    [[ "$reviewed" == "$base" ]] || { echo "dbt base mismatch" >&2; exit 1; }
    docker build --pull --platform linux/amd64 \
      --build-arg "DBT_BASE_IMAGE=${base}" \
      --tag "${tag}" "${context}" ;;
esac
