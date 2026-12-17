#!/usr/bin/env bash
# Pre-implementation CI helper (pass 11, candidate; never run on this branch).
#
# Short-lived credentials from the GitHub Actions OIDC token, without third-party
# actions (the job needs permissions: id-token: write):
#
#   oidc.sh aws <role-arn> <session-name>
#       AssumeRoleWithWebIdentity (audience sts.amazonaws.com) in ca-central-1; exports
#       AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY, AWS_SESSION_TOKEN and AWS_REGION to
#       the following steps (masked). The role trust policy pins the exact subject
#       repo:<owner>/<repo>:environment:<env> (infra/modules/delivery_pipeline).
#
#   oidc.sh jfrog <platform-url> <provider-name> <audience>
#       JFrog Platform OIDC token exchange (POST /access/api/v1/oidc/token,
#       grant_type urn:ietf:params:oauth:grant-type:token-exchange): the GitHub token is
#       exchanged for a short-lived access token of the identity mapping configured
#       by infra/modules/jfrog_platform_oidc. Exports JFROG_ACCESS_TOKEN and
#       JFROG_USERNAME (masked).
#
#   oidc.sh registry-login <ecr|artifactory> <registry-host>
#       Writes one registry auth file (REGISTRY_AUTH_FILE, mode 0600 under RUNNER_TEMP)
#       used by docker, cosign and skopeo; nothing is written to ~/.docker.
#
# No value is printed. Each token is masked before it is written to GITHUB_ENV.
# Response formats follow the AWS STS API reference and the JFrog Platform REST API
# documentation; they are NOT_VERIFIED here (no run on this branch).
set -euo pipefail

github_token() {
  local audience="$1" response
  [[ -n "${ACTIONS_ID_TOKEN_REQUEST_URL:-}" && -n "${ACTIONS_ID_TOKEN_REQUEST_TOKEN:-}" ]] \
    || { echo "OIDC token request is not available (permissions: id-token: write)" >&2; exit 1; }
  response="$(curl --fail --silent --show-error --proto '=https' --tlsv1.2 \
    -H "Authorization: bearer ${ACTIONS_ID_TOKEN_REQUEST_TOKEN}" \
    --get --data-urlencode "audience=${audience}" "${ACTIONS_ID_TOKEN_REQUEST_URL}")"
  jq -er '.value' <<<"${response}"
}

export_masked() {
  local name="$1" value="$2"
  echo "::add-mask::${value}"
  echo "${name}=${value}" >> "${GITHUB_ENV:?GITHUB_ENV is required}"
}

aws_login() {
  local role_arn="$1" session="$2" token response
  [[ "${role_arn}" =~ ^arn:aws:iam::[0-9]{12}:role/[A-Za-z0-9+=,.@_/-]{1,512}$ ]] || { echo "role ARN invalid" >&2; exit 1; }
  [[ "${session}" =~ ^[A-Za-z0-9+=,.@_-]{2,64}$ ]] || { echo "session name invalid" >&2; exit 1; }
  token="$(github_token sts.amazonaws.com)"
  response="$(AWS_REGION=ca-central-1 aws sts assume-role-with-web-identity \
    --role-arn "${role_arn}" --role-session-name "${session}" \
    --web-identity-token "${token}" --duration-seconds 3600 --output json)"
  export_masked AWS_ACCESS_KEY_ID "$(jq -er '.Credentials.AccessKeyId' <<<"${response}")"
  export_masked AWS_SECRET_ACCESS_KEY "$(jq -er '.Credentials.SecretAccessKey' <<<"${response}")"
  export_masked AWS_SESSION_TOKEN "$(jq -er '.Credentials.SessionToken' <<<"${response}")"
  echo "AWS_REGION=ca-central-1" >> "${GITHUB_ENV}"
}

jfrog_login() {
  local url="$1" provider="$2" audience="$3" token response
  [[ "${url}" =~ ^https://[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)+$ ]] || { echo "JFrog URL invalid" >&2; exit 1; }
  [[ "${provider}" =~ ^[a-z0-9][a-z0-9-]{1,62}$ && -n "${audience}" ]] || { echo "provider or audience invalid" >&2; exit 1; }
  # Only a trusted caller can supply a reviewed mapping. The CLI accepts no identity assertion.
  local approved_url="${4:-}" approved_provider="${5:-}" approved_audience="${6:-}" approved_username="${7:-}"
  [[ "${url}" == "${approved_url}" && "${provider}" == "${approved_provider}" &&
     "${audience}" == "${approved_audience}" && "${approved_username}" =~ ^[^[:space:][:cntrl:]]+$ ]] ||
    { echo "Independent JFrog mapping required" >&2; exit 1; }
  token="$(github_token "${audience}")"
  response="$(jq -n --arg t "${token}" --arg p "${provider}" \
      '{grant_type:"urn:ietf:params:oauth:grant-type:token-exchange", subject_token_type:"urn:ietf:params:oauth:token-type:id_token", subject_token:$t, provider_name:$p}' \
    | curl --fail --silent --show-error --proto '=https' --tlsv1.2 \
        -H 'Content-Type: application/json' --data @- "${url}/access/api/v1/oidc/token")"
  local access_token username
  access_token="$(jq -er '.access_token' <<<"${response}")"
  username="$(jq -er '.username | select(type == "string" and length > 0) |
    select(all(explode[]; . > 32 and . != 127))' <<<"${response}")"
  [[ "${username}" == "${approved_username}" ]] || { echo "JFrog identity mismatch" >&2; exit 1; }
  export_masked JFROG_ACCESS_TOKEN "${access_token}"
  export_masked JFROG_USERNAME "${username}"
}

registry_login() {
  local kind="$1" host="$2" auth_file user secret
  auth_file="${RUNNER_TEMP:?}/registry-auth.json"
  case "${kind}" in
    ecr)
      [[ "${host}" =~ ^[0-9]{12}\.dkr\.ecr\.ca-central-1\.amazonaws\.com$ ]] || { echo "ECR host invalid" >&2; exit 1; }
      user=AWS
      secret="$(aws ecr get-login-password --region ca-central-1)" ;;
    artifactory)
      [[ "${host}" =~ ^[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)+$ ]] || { echo "Artifactory host invalid" >&2; exit 1; }
      user="${JFROG_USERNAME:?run oidc.sh jfrog first}"
      secret="${JFROG_ACCESS_TOKEN:?run oidc.sh jfrog first}" ;;
    *) echo "registry kind must be ecr or artifactory" >&2; exit 1 ;;
  esac
  echo "::add-mask::${secret}"
  umask 077
  [[ -f "${auth_file}" ]] || echo '{"auths":{}}' > "${auth_file}"
  jq --arg h "${host}" --arg a "$(printf '%s:%s' "${user}" "${secret}" | base64 -w0)" \
    '.auths[$h] = {auth: $a}' "${auth_file}" > "${auth_file}.new"
  mv "${auth_file}.new" "${auth_file}"
  # docker and cosign read DOCKER_CONFIG/config.json, skopeo reads REGISTRY_AUTH_FILE.
  mkdir -p "${RUNNER_TEMP}/docker-config"
  cp "${auth_file}" "${RUNNER_TEMP}/docker-config/config.json"
  {
    echo "REGISTRY_AUTH_FILE=${auth_file}"
    echo "DOCKER_CONFIG=${RUNNER_TEMP}/docker-config"
  } >> "${GITHUB_ENV}"
}

command="${1:-}"; shift || true
case "${command}" in
  aws) aws_login "$@" ;;
  jfrog) [[ $# == 3 ]] || exit 2; jfrog_login "$@" ;;
  registry-login) registry_login "$@" ;;
  *) echo "usage: oidc.sh aws|jfrog|registry-login ..." >&2; exit 2 ;;
esac
