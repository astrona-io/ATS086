# Allow Egress By DNS Name And Entities

Pod `shuttle` in namespace `starfleet-086-010-03-03` may only talk to a short list of destinations. Everything else it sends must be dropped.

Create a CiliumNetworkPolicy named `shuttle-egress` in `starfleet-086-010-03-03` that selects only the `shuttle` pod and has egress rules that:

1. allow DNS to the CoreDNS pods (label `k8s-app: kube-dns` in `kube-system`) on port 53 through the Cilium DNS proxy, for every name, so `shuttle` resolves `probe.starfleet-086-010-03-03.svc.cluster.local`;
2. allow TCP 443 to the name `example.com` only, with a `toFQDNs` rule, and make Cilium learn its addresses;
3. allow the `kube-apiserver` entity;
4. allow the `host` entity on TCP port 10250 only;
5. allow nothing else, so `shuttle` times out to the Service `probe`.

Do not use the `world`, `cluster`, `remote-node` or `all` entities or address ranges. Do not create any other policy.
