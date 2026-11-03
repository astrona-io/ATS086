# Prerequisites

- The `astrona` command-line tool, installed and working.
- A container engine that kind can use (Podman or Docker) with about 4 GiB of free memory.
- `kubectl` and `helm`.
- Basic knowledge of Pods, Deployments, Services and namespaces.

The lab starts a kind cluster (Kubernetes v1.35.0), installs Envoy Gateway v1.9.3 from its OCI Helm chart, and creates a self-signed certificate Secret with `openssl` on the host. Network access to Docker Hub and the image registries is required.
