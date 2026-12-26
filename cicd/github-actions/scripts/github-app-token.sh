#!/usr/bin/env bash
# Pre-implementation CI helper (pass 11, candidate; never run on this branch).
#
# Installation access token for the release-writer GitHub App without a third-party
# action, following the GitHub REST documentation ("Generating a JSON Web Token for a
# GitHub App", "Create an installation access token for an app"):
#   1. RS256 JWT (iat now-60 s, exp now+540 s, iss = App client ID) signed with openssl;
#   2. GET /repos/{owner}/{repo}/installation (the App must be installed on exactly
#      this repository);
#   3. POST /app/installations/{id}/access_tokens limited to this repository and to
#      contents:write and pull_requests:write.
#
# Inputs (environment): RELEASE_APP_CLIENT_ID (repository variable) and
# RELEASE_APP_SIGNING_KEY (GitHub environment secret of release-<env>; never echoed).
# Output: GH_TOKEN exported to the following steps (masked). The signing material
# lives only in a 0600 file under RUNNER_TEMP for the duration of this script.
set -euo pipefail

: "${RELEASE_APP_CLIENT_ID:?}" "${RELEASE_APP_SIGNING_KEY:?}" "${GITHUB_REPOSITORY:?}" "${RUNNER_TEMP:?}"
[[ "${RELEASE_APP_CLIENT_ID}" =~ ^[A-Za-z0-9.]{8,40}$ ]] || { echo "App client ID invalid" >&2; exit 1; }

b64url() { openssl base64 -A | tr '+/' '-_' | tr -d '='; }

umask 077
material="$(mktemp "${RUNNER_TEMP}/app-signing.XXXXXX")"
trap 'rm -f "${material}"' EXIT
printf '%s\n' "${RELEASE_APP_SIGNING_KEY}" > "${material}"

now="$(date +%s)"
header="$(printf '{"alg":"RS256","typ":"JWT"}' | b64url)"
payload="$(jq -cn --argjson iat "$((now - 60))" --argjson exp "$((now + 540))" --arg iss "${RELEASE_APP_CLIENT_ID}" \
  '{iat:$iat, exp:$exp, iss:$iss}' | b64url)"
signature="$(printf '%s.%s' "${header}" "${payload}" | openssl dgst -sha256 -sign "${material}" -binary | b64url)"
jwt="${header}.${payload}.${signature}"
rm -f "${material}"

api() {
  curl --fail --silent --show-error --proto '=https' --tlsv1.2 \
    -H "Accept: application/vnd.github+json" -H "X-GitHub-Api-Version: 2022-11-28" "$@"
}

installation="$(api -H "Authorization: Bearer ${jwt}" "https://api.github.com/repos/${GITHUB_REPOSITORY}/installation" | jq -er '.id')"
[[ "${installation}" =~ ^[0-9]+$ ]] || { echo "installation not found" >&2; exit 1; }
token="$(jq -n --arg r "${GITHUB_REPOSITORY#*/}" '{repositories:[$r], permissions:{contents:"write", pull_requests:"write"}}' \
  | api -X POST -H "Authorization: Bearer ${jwt}" --data @- \
      "https://api.github.com/app/installations/${installation}/access_tokens" | jq -er '.token')"
echo "::add-mask::${token}"
echo "GH_TOKEN=${token}" >> "${GITHUB_ENV:?}"
