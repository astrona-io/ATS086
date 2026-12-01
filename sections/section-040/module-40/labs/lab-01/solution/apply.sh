#!/usr/bin/env bash
set -euo pipefail
context="${ASTRONA_KUBE_CONTEXT:-kind-astro-ats-086-lab-040-04-01}"
if [[ "$(kubectl config current-context)" != "$context" ]]; then
  printf 'Refusing to operate on another Kubernetes context\n' >&2
  exit 1
fi
solution_directory="$(cd "$(dirname "$0")" && pwd)"
jwks="$(kubectl -n starfleet-086-040-04-01 get configmap jwt-demo -o jsonpath='{.data.jwks}')"
sed "s|JWKS_FROM_CONFIGMAP|${jwks}|" "$solution_directory/requestauthentication-probe-jwt.yaml" | kubectl apply -f -
kubectl apply -f "$solution_directory/authorizationpolicy-probe-require-jwt.yaml"
