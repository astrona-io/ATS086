---
draft: true
exam_objectives:
- Securing Traffic with Network Policies
---
# Summary

Cilium keeps an endpoint for every pod, and each endpoint holds an identity that comes from its labels and a policy state for ingress and for egress. The enforcement mode decides which pods are isolated without a policy. The endpoint list proves whether a policy selects a pod, on the node where the pod runs.

Hubble records every flow with a verdict. A policy drop appears as `DROPPED` with the reason `Policy denied`. An ingress drop is recorded on the node of the destination pod. The monitor shows datapath events on one node. Audit mode allows traffic and records the flows that a policy would drop as `AUDIT`, so a policy can be checked before it is enforced.

A fixed troubleshooting order works from the exit code of the client to the Service endpoints, the policy objects, the endpoint list, Hubble flows and DNS. A timeout, a refusal and a failed name lookup point to different causes, and one change at a time keeps the cause clear.

- Exit code `28` is a timeout, `7` is a refusal and `6` is a failed name lookup.
- `cilium-dbg endpoint list` shows isolation per direction.
- `hubble observe --verdict DROPPED` shows blocked flows.
- Audit mode is set per endpoint and must be turned off.

<!-- astrona:playground:destroy -->
