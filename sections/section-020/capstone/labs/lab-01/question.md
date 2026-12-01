# Encrypt And Harden Cluster Traffic

Cilium in `kube-system` (Helm release `cilium`) runs without encryption, in VXLAN tunnel mode, with the pod range `10.244.0.0/16`. A security review requires that pod traffic between nodes is encrypted with WireGuard, that no node sends it in plain text and that no node accepts it in plain text. In namespace `starfleet-086-020-cap`, pod `shuttle` calls the Service `probe` on the other node and must keep working.

1. Enable WireGuard: every Cilium agent reports `Wireguard` with one peer, and every `CiliumNode` publishes the public key that its agent reports.
2. Enable strict ingress mode: `cilium-config` has `enable-encryption-strict-mode-ingress: "true"`, and every running agent loaded it.
3. Enable strict egress mode for `10.244.0.0/16` with remote node identities allowed, loaded by every running agent.
4. `shuttle` receives HTTP 200 from `http://probe.starfleet-086-020-cap:9898/healthz`, and the requests arrive at the `probe` node through `cilium_wg0`.

Keep every other value of the release, do not enable node encryption (`encryption.nodeEncryption`), and do not change the workloads.
