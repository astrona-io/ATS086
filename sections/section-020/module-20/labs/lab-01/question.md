# Enforce Strict Ingress Encryption

Cilium in `kube-system` (Helm release `cilium`) encrypts pod traffic with WireGuard, in VXLAN tunnel mode. The nodes still accept plain pod traffic that arrives from another node. Make every node drop it.

1. Upgrade the Helm release `cilium` so it sets `encryption.strictMode.ingress.enabled=true` and keeps WireGuard and every other value. The ConfigMap `cilium-config` must have `enable-encryption-strict-mode-ingress: "true"` and `enable-wireguard: "true"`.
2. Every running Cilium agent loaded strict ingress mode.
3. Every agent still runs WireGuard with one peer, and `shuttle` still reaches `http://probe.starfleet-086-020-02-01:9898/healthz` through `cilium_wg0`.

Do not change the workloads, and do not enable node encryption (`encryption.nodeEncryption`).
