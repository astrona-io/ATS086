# Test A Policy In Audit Mode

A new ingress policy for the `probe` pods in namespace `starfleet-086-010-04-04` must be tested before it can drop anything. Clients keep calling `probe` while you work.

1. Enable policy audit mode on the Cilium endpoint of the `probe` pod only. Do not change `cilium-config`.
2. Create a CiliumNetworkPolicy named `probe-ingress` in `starfleet-086-010-04-04` that selects the `probe` pods and admits only pods labelled `app: shuttle` on TCP port 9898.
3. Leave audit mode on, so that pod `drifter` in namespace `outpost-086-010-04-04` still gets HTTP 200 from `probe`, and Hubble records its flows with the verdict `AUDIT`.

Do not create any other policy.
