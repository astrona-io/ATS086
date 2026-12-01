# Add Node-To-Node Encryption To WireGuard

Cilium in `kube-system` (Helm release `cilium`) encrypts pod traffic with WireGuard. Traffic between the nodes themselves still crosses the network in plain form. Extend the encryption to node traffic and record which node stays out.

1. Upgrade the Helm release `cilium` so it sets `encryption.nodeEncryption=true` and keeps WireGuard and every other value. The ConfigMap `cilium-config` must have `encrypt-node: "true"` and `enable-wireguard: "true"`.
2. Every running agent loaded node encryption: the worker reports `NodeEncryption: Enabled` and the control-plane node reports `NodeEncryption: OptedOut`.
3. Create the ConfigMap `node-encryption-report` in `starfleet-086-020-02-01` with the key `opted-out` set to the name of the node that opted out.
4. Every agent still runs WireGuard with one peer, and `shuttle` still reaches `http://probe.starfleet-086-020-02-01:9898/healthz` through `cilium_wg0`.

Do not change the workloads, and do not change the labels of the nodes.
