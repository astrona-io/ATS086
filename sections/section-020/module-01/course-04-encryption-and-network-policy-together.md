---
draft: true
exam_objectives:
- Implementing Node and Pod Level Encryption
---
# Encryption And Network Policy Together

Encryption and network policy answer two different questions. Encryption protects traffic from anyone who can read the network between nodes. Policy decides which pods may talk at all. A cluster that uses only one of them leaves a gap, so this part shows how the two fit together and how to test both.

## Different jobs

A NetworkPolicy decides whether a connection may start. It acts on the pod, at the node where the pod runs, before the packet leaves or after it arrives. WireGuard encryption acts on packets that leave the node. It does not check who sent the connection or whether policy allowed it.

This gives four cases. With neither, traffic is open and readable. With policy only, traffic is restricted but readable on the wire. With encryption only, every pod can still reach every other pod, but an observer on the network sees ciphertext. With both, only allowed connections exist and an observer sees ciphertext.

## Policy still applies when encryption is on

Cilium evaluates policy using the identity of the source and destination pods. Enabling WireGuard does not change that. Packets that are blocked by policy never reach the encryption step on the sending node, or are dropped after decryption at the receiving node. The result for the application is the same as without encryption.

<!-- astrona:playground:renew -->

Check this in the playground. With WireGuard on, a policy still blocks `drifter`. Save this as `probe-from-shuttle.yaml`:

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: probe-from-shuttle
  namespace: starfleet
spec:
  podSelector:
    matchLabels:
      app: probe
  policyTypes:
  - Ingress
  ingress:
  - from:
    - podSelector:
        matchLabels:
          app: shuttle
    ports:
    - protocol: TCP
      port: 9898
```

Apply it and send one request from the allowed client.

```sh
kubectl apply -f probe-from-shuttle.yaml
kubectl -n starfleet exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
```

The request prints `200` and crosses the nodes through the tunnel, because `shuttle` and `probe` run on different nodes in this playground.

## Policy is not a substitute for encryption

An attacker on the node network can still copy the packets of an allowed connection. A policy never hides the payload. Likewise, encryption does not stop a compromised pod from connecting to any other pod, because the tunnel carries every connection that policy allows.

For the exam, remember the pair: policy limits who connects, and encryption limits who can read the traffic in transit. Many compliance rules ask for both.

## Seeing the difference on the wire

The WireGuard interface of a node carries the cleartext traffic of the pods, and the physical interface carries the encrypted UDP packets. Capturing on the first interface shows HTTP requests. Capturing on the second shows UDP traffic on the WireGuard port with no readable HTTP.

```sh
kubectl -n kube-system exec ds/cilium -c cilium-agent -- cilium-dbg status | grep -i encryption
```

The status line names the interface and the UDP port that the tunnel uses. Use that port in a packet capture filter when you want to confirm that the traffic between nodes is encrypted.

## Policy and the encrypted path in troubleshooting

When a request fails, test the layers in order. First check policy, because a drop there is the most common cause. Then check that the agents report WireGuard and that the peer count matches. Last, check the node network for the UDP port of the tunnel, because a firewall that blocks that UDP port stops all cross-node pod traffic.

## What you know now

Policy and encryption work at different points and do not replace each other. Policy still applies with WireGuard on, with the same results. A policy-allowed connection between nodes is encrypted, and a firewall between nodes must allow the WireGuard UDP port.

## Common pitfalls

> [!WARNING]
> - **Assuming encryption makes policy unnecessary.** Any pod can still connect to any other pod.
> - **Assuming policy hides traffic.** Policy does not encrypt anything.
> - **Blocking the tunnel port on the node network.** All cross-node pod traffic then fails, and the symptom looks like a policy problem.
