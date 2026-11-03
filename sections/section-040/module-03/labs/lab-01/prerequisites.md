# Prerequisites

- The `astrona` command-line tool, installed and working.
- A container engine that kind can use (Podman or Docker) with about 4 GiB of free memory.
- `kubectl`.
- Basic knowledge of Pods, ServiceAccounts, namespaces and YAML.

The lab starts a two-node kind cluster (Kubernetes v1.35.0) with the default network plugin and creates two ServiceAccounts and two client pods in `starfleet`, and the empty namespace `outpost`.
