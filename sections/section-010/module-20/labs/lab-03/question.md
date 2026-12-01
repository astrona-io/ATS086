# Lock Down A Namespace In Both Directions

Namespace `starfleet-086-010-02-03` runs the `probe` and `ledger` pods (TCP 9898) and the client pod `shuttle`. Namespace `outpost-086-010-02-03` runs the clients `auditor` (label `role: auditor`) and `drifter`. Today every pod reaches every other pod.

In `starfleet-086-010-02-03`:

1. create a NetworkPolicy named `default-deny-all` that selects every pod and denies all ingress and egress, so `drifter` cannot reach `ledger`;
2. create a NetworkPolicy named `shuttle-egress` that lets `shuttle` reach the Service `probe` by name, which needs DNS to the `k8s-app: kube-dns` pods in `kube-system` over UDP and TCP 53;
3. allow `shuttle` egress only to the `probe` pods on TCP 9898, besides DNS, so it cannot reach `ledger`;
4. create a NetworkPolicy named `probe-ingress` that allows TCP 9898 into the `probe` pods from `shuttle` and from pods labelled `role: auditor` in `outpost-086-010-02-03`, selected by namespace name, so `auditor` gets through and `drifter` does not.

Do not create any NetworkPolicy in `outpost-086-010-02-03`.
