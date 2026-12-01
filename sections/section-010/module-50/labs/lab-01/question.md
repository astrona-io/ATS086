# Use Port Ranges, Named Ports And IP Exceptions

Pod `shuttle` in namespace `starfleet-086-010-05-01` may open connections to everything. The `probe` and `ledger` pods each serve HTTP on the container port named `http` (TCP 9898), metrics on `http-metrics` (TCP 9797) and gRPC on `grpc` (TCP 9999).

In `starfleet-086-010-05-01`, create a NetworkPolicy named `shuttle-egress` that:

1. selects only the pod labelled `app: shuttle` and isolates egress only, so `shuttle` cannot reach port 9999 of `ledger`;
2. allows UDP and TCP port 53 to the pods labelled `k8s-app: kube-dns` in namespace `kube-system`;
3. allows the TCP port range 9797 to 9898 to the `ledger` pods with one `ports` entry using `endPort`;
4. allows the port named `http` to the `probe` pods, so port 9797 of `probe` stays blocked;
5. allows TCP 443 to `0.0.0.0/0` except `10.0.0.0/8` and `169.254.169.254/32`.

Do not change the Deployments, Services or pods.
