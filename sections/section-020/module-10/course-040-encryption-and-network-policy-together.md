# Encryption And Network Policy Together

Encryption and network policy answer two different questions. Encryption decides who can read traffic on the network between nodes. Policy decides which pods may talk at all. A cluster that uses only one of them leaves a gap, so this page shows how the two fit together.

## Different jobs

A NetworkPolicy decides whether a connection may start. Cilium enforces it on the node where the pod runs, before the packet leaves the source pod or before it reaches the destination pod. WireGuard acts on packets that leave the node. It does not check who opened the connection.

That gives four cases:

| Policy | Encryption | Result |
| --- | --- | --- |
| No | No | Every pod reaches every pod, and the traffic is readable on the wire. |
| Yes | No | Only allowed connections exist, but they are readable on the wire. |
| No | Yes | Every pod reaches every pod, but the wire shows only encrypted data. |
| Yes | Yes | Only allowed connections exist, and the wire shows only encrypted data. |

## Policy still applies with encryption on

Cilium enforces policy with the identity of the source and destination pods. WireGuard does not change that. A packet that policy blocks never reaches the tunnel on the sending node, or is dropped after decryption on the receiving node. For the application, the result is the same as without encryption.

Try it in the playground with WireGuard on. Save this policy as `networkpolicy-probe-from-shuttle.yaml`:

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

Apply it and send a request from the allowed client:

```sh
kubectl apply -f networkpolicy-probe-from-shuttle.yaml
kubectl -n starfleet exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
```

The request prints `200` and travels through the tunnel, because `shuttle` and `probe` run on different nodes. Now change the label in the `from` rule to `app: nobody`, apply the file again and repeat the request. It times out, with WireGuard still on. Delete the policy when you are done:

```sh
kubectl delete -f networkpolicy-probe-from-shuttle.yaml
```

## One does not replace the other

Someone on the node network can still copy the packets of an allowed connection, so a policy never hides the payload. And encryption does not stop a compromised pod from connecting to any other pod, because the tunnel carries every connection that policy allows. Many compliance rules ask for both.

A service mesh is a second way to encrypt pod traffic. Istio, for example, can use mutual TLS (mTLS) between workloads. It encrypts at the application connection, between sidecars or node proxies, while Cilium encrypts at the network layer between nodes.

## Troubleshoot in layers

When a request between nodes fails, test the layers in this order:

1. **Policy.** A drop by policy is the most common cause. Check the policies that select the source and the destination.
2. **Agents.** Check that every agent reports WireGuard and the right number of peers.
3. **Node network.** Check that UDP port 51871 is open between the nodes. A firewall that blocks it stops all pod traffic between nodes, and the symptom looks like a policy problem.

## Common pitfalls

> [!WARNING]
> - **Assuming encryption makes policy unnecessary.** Any pod can still connect to any other pod.
> - **Assuming policy hides traffic.** Policy does not encrypt anything.
> - **Blaming policy for a blocked tunnel port.** When every connection between nodes fails but same-node traffic works, check UDP 51871 first.
