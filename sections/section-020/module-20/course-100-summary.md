# Summary

Pod encryption leaves node traffic plain: traffic between nodes, from pods to nodes, from nodes to pods and of host-network pods. Node-to-node encryption closes this gap for WireGuard. IPsec is the second way Cilium encrypts pod traffic.

Node-to-node encryption is an addition to WireGuard. You turn it on with `encryption.nodeEncryption=true`, and the chart writes `encrypt-node: "true"` to `cilium-config`. The agents add the node addresses to the allowed IPs of each peer, so node traffic uses the same tunnel. Nodes with the label `node-role.kubernetes.io/control-plane` opt out, because the tunnel setup needs the API server first. The `Encryption:` line of `cilium-dbg status` shows `NodeEncryption: Enabled` on a worker and `OptedOut` on a control-plane node. The feature is beta, and redirected load balancer traffic with XDP acceleration or DSR is not covered.

IPsec reads a pre-shared key from the Secret `cilium-ipsec-keys` in the namespace of Cilium. The key line has four fields: key ID with a plus sign, algorithm, key in hexadecimal and size, for example `3+ rfc4106(gcm(aes)) <40 hex characters> 128`. The plus sign gives every pair of nodes its own derived key. The key ID is the SPI of the IPsec states, which you see with `ip xfrm state`. To rotate, write the next key ID, from 1 to 15 and then back to 1, with new key material. The agents watch the Secret and install the new key without a restart. They remove the old one after `encryption.ipsec.keyRotationDuration`.

WireGuard suits clusters that want automatic keys. IPsec suits clusters that must name an approved algorithm. A service mesh with mTLS is a second way to encrypt pod traffic and also proves workload identity. Service traffic is encrypted because the Service address becomes a pod address before the packet leaves the node.

Key facts to remember:

- `encryption.nodeEncryption` works only with WireGuard. Control-plane nodes opt out.
- The IPsec Secret is `cilium-ipsec-keys` in `kube-system`, with one key named `keys`.
- Rotate with the next key ID and new key material. Keep the algorithm and size, and do not restart.
- IPsec traffic is ESP, not TCP or UDP.

<!-- astrona:playground:destroy -->
