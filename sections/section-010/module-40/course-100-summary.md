# Summary

Cilium keeps an endpoint for every pod. Each endpoint holds an identity that comes from the labels and the namespace, and a policy state for ingress and for egress. The enforcement mode in the key `enable-policy` of `cilium-config` decides which pods are in default deny without a policy: `default` follows Kubernetes, `always` puts every pod in default deny, and `never` ignores every policy. The agents read the mode when they start, so a change needs a restart.

Hubble records every flow with a verdict. A policy drop appears as `DROPPED` with the reason `Policy denied`, and an ingress drop is recorded on the node of the destination pod. The filters `--verdict`, `--from-pod`, `--to-pod`, `--type policy-verdict` and `-o json` narrow the output to the flow that matters. Hubble Relay collects the flows of every node, and the Hubble UI shows the same flows as `hubble observe`.

Audit mode lets a policy run without dropping anything. The flows that the policy would drop appear as `AUDIT`. It can be set for one endpoint with `cilium-dbg endpoint config`, which an agent restart resets, or for every endpoint with `policy-audit-mode` in `cilium-config`. The monitor shows datapath events of one node, and the counter `cilium_drop_count_total` supports alerts.

A fixed troubleshooting order works from the exit code of the client to the Service endpoints, the policy objects, the endpoint list, the Hubble flows and DNS. One change at a time keeps the cause clear.

Key facts to remember:

- Exit code `28` is a timeout and `7` is a refused connection.
- `cilium-dbg endpoint list` in the agent of the pod's node shows default deny per direction.
- `hubble observe --verdict DROPPED --to-pod <namespace>/<pod>` shows blocked flows to a pod.
- Audit mode records `AUDIT` flows and must be turned off after the test.

<!-- astrona:playground:destroy -->
