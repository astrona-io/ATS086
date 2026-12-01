#!/usr/bin/env bash
# Reference solution: install tcpdump in the Cilium agent on the probe node,
# capture the traffic on eth0, then record the findings in capture-report.
set -euo pipefail
context="${ASTRONA_KUBE_CONTEXT:-kind-astro-ats-086-lab-020-03-02}"
if [[ "$(kubectl config current-context)" != "$context" ]]; then
  printf 'Refusing to operate on another Kubernetes context\n' >&2
  exit 1
fi
solution_directory="$(cd "$(dirname "$0")" && pwd)"
namespace=starfleet-086-020-03-02
probe_node="$(kubectl -n "$namespace" get pods -l app=probe -o jsonpath='{.items[0].spec.nodeName}')"
agent="$(kubectl -n kube-system get pods -l k8s-app=cilium --field-selector spec.nodeName="$probe_node" -o jsonpath='{.items[0].metadata.name}')"
kubectl -n kube-system exec "$agent" -c cilium-agent -- sh -c 'command -v tcpdump >/dev/null || (apt-get update && apt-get -y install tcpdump)' >/dev/null
wireguard_port="$(kubectl -n kube-system exec "$agent" -c cilium-agent -- cilium-dbg status | sed -n 's/^Encryption:.*Port: \([0-9]*\).*/\1/p' | head -n 1)"
capture="$(kubectl -n kube-system exec "$agent" -c cilium-agent -- timeout 12 tcpdump -n -A -i eth0 tcp port 7070 2>/dev/null || true)"
flight_code="$(printf '%s\n' "$capture" | sed -n 's/.*X-Flight-Code: \([0-9a-f]*\).*/\1/p' | head -n 1)"
test -n "$wireguard_port" && test -n "$flight_code"
sed -e "s/WIREGUARD_PORT/$wireguard_port/" -e "s/FLIGHT_CODE/$flight_code/" "$solution_directory/configmap-capture-report.yaml" | kubectl apply -f -
