#!/usr/bin/env bash
# The Helm release has strict mode enabled for 10.244.0.0/16
set -uo pipefail
fail() { echo "FAIL: $*"; exit 1; }
pass() { echo "PASS: $*"; exit 0; }
http_code() { kubectl -n "$1" exec "$2" -- curl -s -m 8 -o /dev/null -w '%{http_code}' "$3" 2>/dev/null || true; }
values="$(helm -n kube-system get values cilium -o json 2>/dev/null)" || fail "cannot read the Helm values of cilium"
echo "$values" | python3 -c '
import json, sys
strict = json.load(sys.stdin).get("encryption", {}).get("strictMode", {})
assert strict.get("enabled") is True, "strictMode.enabled is not true"
assert strict.get("cidr") == "10.244.0.0/16", "strictMode.cidr is " + str(strict.get("cidr"))
' || fail "strict mode values are not set"
pass "strict mode is set for 10.244.0.0/16"
