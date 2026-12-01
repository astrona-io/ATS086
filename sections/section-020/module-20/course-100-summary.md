# Summary

In VXLAN tunnel mode, Cilium 1.21.0-pre.4 sends every packet in the tunnel through `cilium_wg0`. Pod traffic between nodes is encrypted, and so is traffic from a node or a host-network pod to a pod on another node. Traffic to a node address does not use the tunnel and stays plain. IPsec is the second way Cilium encrypts pod traffic.

WireGuard node encryption (`encryption.nodeEncryption`) is deprecated upstream and targeted for removal in Cilium v1.22. In 1.21.0-pre.4 it also crashes the agents, so this course does not use it.

Strict ingress mode drops pod traffic that arrives from another node without passing through the WireGuard tunnel. You turn it on with `encryption.strictMode.ingress.enabled=true`, and the chart writes `enable-encryption-strict-mode-ingress: "true"` to `cilium-config`. Restart the agents, then check that every agent shows `EnableEncryptionStrictModeIngress` as `true` in `cilium-dbg config -r -o json`. It needs WireGuard, and it does not protect traffic between node addresses.

IPsec reads a pre-shared key from the Secret `cilium-ipsec-keys` in the namespace of Cilium. The key line has four fields: key ID with a plus sign, algorithm, key in hexadecimal and size, for example `3+ rfc4106(gcm(aes)) <40 hex characters> 128`. The plus sign gives every pair of nodes its own derived key. The key ID is the SPI of the IPsec states, which you see with `ip xfrm state`. To rotate, write the next key ID, from 1 to 15 and then back to 1, with new key material. The agents watch the Secret and install the new key without a restart. They remove the old one after `encryption.ipsec.keyRotationDuration`.

WireGuard suits clusters that want automatic keys. IPsec suits clusters that must name an approved algorithm. A service mesh with mTLS is a second way to encrypt pod traffic and also proves workload identity. Service traffic is encrypted because the Service address becomes a pod address before the packet leaves the node.

Key facts to remember:

- `encryption.strictMode.ingress.enabled` works only with WireGuard. Restart the agents after the upgrade.
- Node encryption is deprecated upstream; this course does not use it.
- The IPsec Secret is `cilium-ipsec-keys` in `kube-system`, with one key named `keys`.
- Rotate with the next key ID and new key material. Keep the algorithm and size, and do not restart.
- IPsec traffic is ESP, not TCP or UDP.

<!-- astrona:playground:destroy -->
