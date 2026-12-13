#!/usr/bin/env bash
# Pre-implementation CI helper (pass 11, candidate; never run on this branch).
#
# Provides digest-pinned tools to the workflow candidates from cicd/tool-images.lock.json
# instead of third-party installer actions or distribution packages:
#   tools.sh install <cosign|cosign_v3|trivy>   copy the binary out of the pinned image
#                                               into ${RUNNER_TEMP}/bin (added to PATH)
#   tools.sh run <checkov|skopeo|sonar-scanner> [args...]
#                                               run the pinned image (no install)
#   tools.sh ref <tool>                         print image@digest
#
# Every pull is image@sha256 from the lock; a tag is never pulled. A lock entry that
# is missing, not a sha256 digest or not the publisher's registry stops the job.
set -euo pipefail

LOCK="${TOOL_LOCK:-cicd/tool-images.lock.json}"
BIN="${RUNNER_TEMP:?RUNNER_TEMP is required}/bin"

ref() {
  local tool="$1" image digest
  image="$(jq -er --arg t "${tool}" '.tools[$t].image' "${LOCK}")"
  digest="$(jq -er --arg t "${tool}" '.tools[$t].digest' "${LOCK}")"
  [[ "${digest}" =~ ^sha256:[0-9a-f]{64}$ ]] || { echo "tool ${tool}: digest is not pinned" >&2; exit 1; }
  case "${image}" in
    ghcr.io/sigstore/cosign/cosign|ghcr.io/aquasecurity/trivy|docker.io/bridgecrew/checkov|quay.io/skopeo/stable|docker.io/sonarsource/sonar-scanner-cli) ;;
    *) echo "tool ${tool}: image ${image} is not an approved publisher registry" >&2; exit 1 ;;
  esac
  printf '%s@%s\n' "${image}" "${digest}"
}

install() {
  local tool="$1" image path name container
  image="$(ref "${tool}")"
  case "${tool}" in
    cosign) path=/ko-app/cosign; name=cosign ;;
    cosign_v3) path=/ko-app/cosign; name=cosign3 ;;
    trivy) path=/usr/local/bin/trivy; name=trivy ;;
    *) echo "tool ${tool} is run as an image, not installed" >&2; exit 1 ;;
  esac
  mkdir -p "${BIN}"
  docker pull --quiet --platform linux/amd64 "${image}" > /dev/null
  # The pulled image is content-addressed: docker refuses a manifest whose digest
  # differs from the requested one.
  container="$(docker create --platform linux/amd64 "${image}")"
  docker cp "${container}:${path}" "${BIN}/${name}"
  docker rm "${container}" > /dev/null
  chmod 0755 "${BIN}/${name}"
  if [[ -n "${GITHUB_PATH:-}" ]]; then echo "${BIN}" >> "${GITHUB_PATH}"; fi
  "${BIN}/${name}" version > /dev/null
}

run() {
  local tool="$1"; shift
  local image
  image="$(ref "${tool}")"
  case "${tool}" in
    checkov)
      # No network: Checkov runs offline with external module download disabled
      # (cicd/checkov/config.yaml); the repository is mounted read-only.
      docker run --rm --network none --platform linux/amd64 --user "$(id -u):$(id -g)" \
        -v "${GITHUB_WORKSPACE:-$PWD}:/repo:ro" -w /repo "${image}" "$@" ;;
    skopeo)
      # Registry credentials come from REGISTRY_AUTH_FILE (written by the login helpers,
      # mode 0600 under RUNNER_TEMP) and are mounted read-only.
      docker run --rm --platform linux/amd64 \
        -v "${REGISTRY_AUTH_FILE:?REGISTRY_AUTH_FILE is required}:/auth.json:ro" \
        -e REGISTRY_AUTH_FILE=/auth.json "${image}" "$@" ;;
    sonar-scanner)
      docker run --rm --platform linux/amd64 --user "$(id -u):$(id -g)" \
        -e SONAR_HOST_URL -e SONAR_TOKEN \
        -v "${GITHUB_WORKSPACE:-$PWD}:/usr/src" "${image}" "$@" ;;
    *) echo "tool ${tool} is installed, not run as an image" >&2; exit 1 ;;
  esac
}

command="${1:-}"; shift || true
case "${command}" in
  ref) ref "$@" ;;
  install) for t in "$@"; do install "${t}"; done ;;
  run) run "$@" ;;
  *) echo "usage: tools.sh ref|install|run <tool> [args]" >&2; exit 2 ;;
esac
