# Prerequisites

- The `astrona` command-line tool, installed and working.
- A container engine that kind can use (Podman or Docker) with about 4 GiB of free memory.
- `kubectl` and `helm`.
- Basic knowledge of Pods, Deployments, Services and namespaces.

The lab starts a kind cluster (Kubernetes v1.35.0) and installs Istio 1.30.7 in sidecar mode from the pinned base and istiod charts. Network access to the Istio chart host and the image registries is required.
