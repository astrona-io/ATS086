# Enforce Strict Egress Encryption

Cilium in `kube-system` (Helm release `cilium`) runs without encryption, in VXLAN tunnel mode, with the pod range `10.244.0.0/16`. Pod traffic to that range must never leave a node in plain form. In namespace `starfleet-086-020-03-01`, pod `shuttle` calls the Service `probe` on the other node and must keep working.

1. Enable WireGuard: every Cilium agent reports `Wireguard` on `cilium_wg0` with one peer.
2. In the Helm release `cilium`, set `encryption.strictMode.egress` with `enabled=true`, `cidr=10.244.0.0/16` and `allowRemoteNodeIdentities=true`, and keep every other value. The ConfigMap `cilium-config` must carry the same three settings.
3. Every running agent loaded strict egress mode for `10.244.0.0/16` with remote node identities allowed.
4. `shuttle` still receives HTTP 200 from `http://probe.starfleet-086-020-03-01:9898/healthz`, and the requests arrive at the `probe` node through `cilium_wg0`.

Do not change the workloads, and do not enable node-to-node encryption.
