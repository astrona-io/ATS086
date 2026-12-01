# Prove Encryption With tcpdump

Cilium in `kube-system` encrypts pod traffic with WireGuard, in VXLAN tunnel mode, without node-to-node encryption. In namespace `starfleet-086-020-03-02`, two clients on one node call a Service on the other node every few seconds: the pod `shuttle` calls the Service `probe`, and the pod `relay`, which runs in the host network, calls the Service `beacon`, whose pod also runs in the host network. An auditor wants proof from the wire of what is encrypted. Capture on the `probe` node and record your findings in the ConfigMap `capture-report` in `starfleet-086-020-03-02`.

1. In the key `wireguard-port`, record the UDP port that carries the encrypted traffic between the nodes.
2. In the key `plain-client`, name the client (`shuttle` or `relay`) whose requests cross the node network unencrypted, and in the key `plain-port`, the TCP port that carries them.
3. In the key `flight-code`, record the value of the `X-Flight-Code` header that the plain client sends.

Do not change the Helm release `cilium` or the workloads.
