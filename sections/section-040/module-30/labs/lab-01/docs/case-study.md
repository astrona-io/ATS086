---
exam_objectives:
- Implementing Pod-level Authentication and Authorization
---
# Starting Environment

The cluster has no service mesh in this lab. The namespace `starfleet-086-040-03-01` has the service accounts `shuttle` and `scout` and the pods with the same names. Each pod has a container named `client` with `curl` and mounts its service account token, the cluster CA certificate and the namespace name under `/var/run/secrets/kubernetes.io/serviceaccount`. No Role or RoleBinding exists in the namespace, so both service accounts get HTTP 403 when they ask the API server for pods.
