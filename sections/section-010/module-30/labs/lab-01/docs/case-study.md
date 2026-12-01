---
exam_objectives:
- Securing Traffic with Network Policies
---
# Starting Environment

The namespace `starfleet-086-010-03-01` runs the Deployment `probe` with one podinfo pod and the Service `probe`, plus the client pod `shuttle`. The Service listens on TCP port 9898 and sends requests to the same port on the pod. podinfo answers `GET /healthz`, `GET /version` and many other paths. The namespace `outpost-086-010-03-01` runs the client pod `drifter`. Each pod has the label `app: <name>`, and the client pods contain `curl`. Cilium 1.21.0-pre.4 is the network plugin. No policy exists, so every pod reaches every other pod.
