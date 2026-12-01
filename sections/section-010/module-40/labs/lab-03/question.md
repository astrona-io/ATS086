# Restore Default Policy Enforcement

The CiliumNetworkPolicy `probe-from-shuttle` in namespace `starfleet-086-010-04-03` should admit only `shuttle` to the `probe` pods. Yet pod `drifter` in namespace `outpost-086-010-04-03` still gets HTTP 200 from the Service `probe`. The policy itself is correct.

Fix the Cilium configuration so that:

1. the ConfigMap `cilium-config` in `kube-system` sets the policy enforcement mode to `default`, and every Cilium agent runs with that setting;
2. `drifter` times out to `probe`;
3. `shuttle` still gets HTTP 200 from `probe`.

Do not change `probe-from-shuttle` and do not create any policy.
