# Limit Egress And Keep DNS Working

Pod `shuttle` in namespace `starfleet-086-010-02-01` may open connections to everything. It should only reach the `probe` pods (label `app: probe`, TCP port 9898) and still resolve Service names.

In `starfleet-086-010-02-01`, create a NetworkPolicy named `shuttle-egress` that:

1. selects only the pod labelled `app: shuttle` and isolates egress only, so `shuttle` cannot reach the Kubernetes API Service;
2. allows `shuttle` to reach the Service `probe` by name;
3. allows TCP 9898 to the `probe` pods only, so `shuttle` cannot reach the `ledger` pods;
4. allows UDP and TCP port 53 to the pods labelled `k8s-app: kube-dns` in namespace `kube-system`, so name lookups work.

Do not change the Deployments, Services or pods.
