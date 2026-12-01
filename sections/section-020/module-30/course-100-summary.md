# Summary

Turning encryption on is only half the job. You also prove that it works and stop traffic from bypassing it.

The configuration shows up in three places: the Helm values, the ConfigMap `cilium-config` and the running agent. `cilium-dbg config -r -o json` shows what an agent loaded when it started, and that is what decides the traffic. `cilium-dbg encrypt status` on every agent shows the mode, the interface `cilium_wg0`, the public key and the number of peers. `cilium-dbg status` adds the listen port 51871 on its `Encryption:` line.

`tcpdump` on the node gives the proof on the wire. Capture inside the agent container, because it runs in the host network of the node. On `cilium_wg0`, packets are plain, because that is the point before encryption. On `eth0`, WireGuard traffic is UDP on port 51871 with an unreadable payload. Traffic that is not encrypted leaves `eth0` as it is, and `tcpdump -A` prints the HTTP request as text. With pod encryption alone, traffic between two node addresses, such as a host-network client calling a host-network server on another node, is such a flow until node encryption is on. With WireGuard in tunnel mode, the VXLAN traffic goes through WireGuard, so UDP 8472 does not show on `eth0`. IPsec traffic is ESP.

Strict egress mode drops pod traffic to a CIDR when it is not encrypted. The Helm values are `encryption.strictMode.egress.enabled`, `encryption.strictMode.egress.cidr` and `encryption.strictMode.egress.allowRemoteNodeIdentities`, which tunnel mode needs. Strict ingress mode, `encryption.strictMode.ingress.enabled`, drops unencrypted pod traffic that arrives at a node and needs WireGuard.

Key facts to remember:

- Check the running agents, not only the Helm values.
- `eth0`: UDP 51871 means encrypted, readable TCP between node addresses means plain, ESP means IPsec.
- Strict mode keys live under `encryption.strictMode.egress`. The old keys without `egress` are ignored.
- A broken tunnel times out between nodes while same-node traffic works. Check peers, keys and UDP 51871.

<!-- astrona:playground:destroy -->
