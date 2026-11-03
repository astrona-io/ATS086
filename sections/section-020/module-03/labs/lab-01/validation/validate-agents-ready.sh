#!/usr/bin/env bash
# Every Cilium agent pod is ready after the change
set -uo pipefail
fail() { echo "FAIL: $*"; exit 1; }
pass() { echo "PASS: $*"; exit 0; }
http_code() { kubectl -n "$1" exec "$2" -- curl -s -m 8 -o /dev/null -w '%{http_code}' "$3" 2>/dev/null || true; }
kubectl -n kube-system rollout status daemonset/cilium --timeout=60s >/dev/null 2>&1 || fail "the cilium DaemonSet is not fully rolled out"
pass "agents are ready"
