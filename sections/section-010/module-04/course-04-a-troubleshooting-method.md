---
draft: true
exam_objectives:
- Securing Traffic with Network Policies
---
# A Troubleshooting Method

Under pressure, people change policies at random. A fixed order of checks finds the cause faster and changes less. This part gives such an order, with the command for each step and three faults that you can reproduce.

## The order

1. Reproduce the failure from the right pod and note the exit code: `28` is a timeout, `7` is a refusal.
2. Check that the Service has endpoints and that the pods are ready.
3. Check that the NetworkPolicy and Cilium policy objects exist and read their selectors.
4. Check the endpoint list: is the destination isolated for ingress, the source for egress?
5. Check Hubble for a `DROPPED` flow and read its reason.
6. Check DNS if the client uses a name.

<!-- astrona:playground:renew -->

Steps 2 and 3 use plain `kubectl`.

```sh
kubectl -n starfleet get endpoints probe
kubectl -n starfleet get networkpolicy,cnp
```

An empty `ENDPOINTS` column means the Service selects no ready pod, and no policy is involved.

## Fault 1: a wrong port

Save this policy as `networkpolicy-wrong-port.yaml`. It allows `shuttle` on port 8080 instead of 9898:

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: allow-shuttle-to-probe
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
      port: 8080
```

Apply it and request the server.

```sh
kubectl apply -f networkpolicy-wrong-port.yaml
kubectl -n starfleet exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
```

The request times out. Hubble shows a `DROPPED` flow from `shuttle` to `probe` with destination port 9898. The policy allows another port, so the port in the flow is the clue. Change `8080` to `9898` and apply again.

## Fault 2: a label that does not match

If the policy says `app: shuttel`, no pod matches the `from` entry. The request times out, and Hubble shows the same drop. The difference is in the policy: `kubectl get pods -n starfleet --show-labels` shows the real label. Compare it with the `from` entry.

## Fault 3: egress closed without DNS

A client with an egress policy that omits DNS cannot resolve names. The failure is not a timeout on the connection. `curl` ends with exit code `6` (could not resolve host) and no flow to the destination appears, because the connection never starts. Hubble shows a dropped flow to port 53 of the DNS pods instead.

## Rules for the method

Change one thing at a time and repeat the same request after each change. Keep the failing request as a one-line command, so you can run it again. Read the evidence before you edit: the exit code, the endpoint list and the flow each narrow the cause. When the cause is found, write down which check showed it.

## What you know now

Troubleshooting follows a fixed order from the client's exit code to the endpoints, the policy objects, Hubble flows and DNS. A wrong port, a wrong label and a missing DNS rule give different evidence. One change at a time keeps the cause clear.

## Common pitfalls

> [!WARNING]
> - **Editing policies before reading a flow.** You may fix a policy that was never the cause.
> - **Changing several policies at once.** You cannot tell which change helped.
> - **Skipping the exit code.** Exit codes `6`, `7` and `28` point to different causes.
