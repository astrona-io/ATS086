# Get Your Machine Ready

Install Astrona, kubectl, kind, Helm, a container runtime such as Podman or Docker, curl, openssl and a shell. Some labs also use jq. Give the container runtime enough memory for a two-node Kubernetes cluster and its controllers.

Launch the module playground from the reading interface. A graded lab launches its own environment and shares no state with the playground. Export only the kubeconfig that Astrona returns for that environment and check the current context before you run commands, so that you never change your own clusters.

The environments download pinned container images and Helm charts. They need no cloud account. All labs and playgrounds are marked UNTESTED: static checks verify the files but do not prove a completed cluster run.
