# Rotate The IPsec Key

Cilium in `kube-system` encrypts pod traffic with IPsec. The key in the Secret `cilium-ipsec-keys` uses key ID 3 and is due for rotation. In namespace `starfleet-086-020-02-03`, pod `shuttle` calls the Service `probe` on the other node and must keep working during the rotation.

1. Replace the key line in the Secret `cilium-ipsec-keys` with key ID `4` and a plus sign, the same algorithm and size, and new random key material (40 hexadecimal characters).
2. Every node has IPsec states with SPI 4, so the agents installed the new key.
3. Every agent still reports `IPsec`, and `shuttle` still receives HTTP 200 from `http://probe.starfleet-086-020-02-03:9898/healthz`.

Do not change the Helm release `cilium`, do not delete the Secret and do not change the workloads.
