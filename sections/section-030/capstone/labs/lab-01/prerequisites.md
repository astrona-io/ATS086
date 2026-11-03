# Prerequisites

- The `astrona` command-line tool, installed and working.
- A container engine that kind can use (Podman or Docker) with about 4 GiB of free memory.
- `kubectl` and `helm`.
- Basic knowledge of Pods, Deployments, Services and namespaces.

The lab starts a kind cluster (Kubernetes v1.35.0), installs Envoy Gateway v1.9.3 from its OCI Helm chart and cert-manager v1.21.3 from the pinned chart, and creates a private CA issuer. Network access to Docker Hub and the image registries is required.
