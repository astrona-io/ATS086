#!/usr/bin/env bash
# The Gateway uses the Secret in vault and is programmed
set -uo pipefail
fail() { echo "FAIL: $*"; exit 1; }
pass() { echo "PASS: $*"; exit 0; }
http_code() { kubectl -n "$1" exec "$2" -- curl -s -m 8 -o /dev/null -w '%{http_code}' "$3" 2>/dev/null || true; }
json="$(kubectl -n starfleet get gateway bridge -o json 2>/dev/null)" || fail "Gateway bridge not found in starfleet"
echo "$json" | jq -e '.spec.listeners[] | select(.protocol=="HTTPS" and .tls.mode=="Terminate" and .tls.certificateRefs[0].name=="bridge-tls" and .tls.certificateRefs[0].namespace=="vault")' >/dev/null || fail "listener must reference bridge-tls in namespace vault"
ok=""
for i in $(seq 1 20); do
  json="$(kubectl -n starfleet get gateway bridge -o json 2>/dev/null)"
  p="$(echo "$json" | jq -r '[.status.conditions[]? | select(.type=="Programmed")][0].status')"
  r="$(echo "$json" | jq -r '[.status.listeners[]?.conditions[]? | select(.type=="ResolvedRefs" and .status!="True")] | length')"
  if [ "$p" = "True" ] && [ "$r" = "0" ]; then ok=1; break; fi
  sleep 3
done
[ -n "$ok" ] || fail "Gateway is not Programmed or a listener has unresolved references"
pass "Gateway resolves the Secret in vault"
