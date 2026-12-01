# Enable WireGuard Pod Traffic Encryption

Cilium runs in `kube-system` as the Helm release `cilium`, without encryption. In namespace `starfleet-086-020-01-01`, pod `shuttle` calls the Service `probe` (port 9898), and the `probe` pod runs on the other node. Their traffic must cross the node network encrypted.

1. Upgrade the Helm release `cilium` so it sets `encryption.enabled=true` and `encryption.type=wireguard`, and keep every value that is already set. The ConfigMap `cilium-config` must have `enable-wireguard: "true"`.
2. Every Cilium agent reports `Wireguard` encryption on `cilium_wg0` with one peer.
3. Every `CiliumNode` publishes, in the annotation `network.cilium.io/wg-pub-key`, the public key that its agent reports.
4. `shuttle` receives HTTP 200 from `http://probe.starfleet-086-020-01-01:9898/healthz`, and the requests arrive at the `probe` node through `cilium_wg0`.

Do not change, move or delete the workloads in `starfleet-086-020-01-01`.
