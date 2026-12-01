# Enable IPsec Encryption

Cilium in `kube-system` (Helm release `cilium`) runs without encryption. Your security team requires IPsec with AES-GCM between the nodes. In namespace `starfleet-086-020-02-02`, pod `shuttle` calls the Service `probe` on the other node and must keep working.

1. Create the Secret `cilium-ipsec-keys` in `kube-system` with one key named `keys`. Its value is one key line: key ID `3` with a plus sign, the algorithm `rfc4106(gcm(aes))`, 20 random bytes written as 40 hexadecimal characters, and the size `128`.
2. Upgrade the Helm release `cilium` so it sets `encryption.enabled=true` and `encryption.type=ipsec`, and keep every other value. The ConfigMap `cilium-config` must have `enable-ipsec: "true"`.
3. Every Cilium agent reports `IPsec` encryption with at least one key in use.
4. Every node has IPsec states whose SPI is the key ID of the Secret, and `shuttle` still receives HTTP 200 from `http://probe.starfleet-086-020-02-02:9898/healthz`.

Do not use WireGuard, and do not change the workloads.
