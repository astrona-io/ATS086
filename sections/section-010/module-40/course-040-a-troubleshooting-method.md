# A Troubleshooting Method

Under pressure, people change policies at random. A fixed order of checks finds the cause faster and changes less. This page gives such an order, with the command for each step, and then three faults that you can reproduce in the playground.

## The order

Each step below either finds the cause or rules out one place where it can be. Work through them from the top:

1. Reproduce the failure from the right pod and note the `curl` exit code: `28` is a timeout, `7` is a refused connection.
2. Check that the Service has ready endpoints.
3. Check which NetworkPolicy and Cilium policy objects exist and read their selectors.
4. Check the endpoint list on the destination's node: is the destination in default deny for ingress, the source for egress?
5. Check Hubble for a `DROPPED` flow and read its source, destination, port and reason.
6. Check DNS if the client uses a name.

The exit code comes first because it splits the faults into groups. A timeout (`28`) usually means that something dropped the packets, and a policy drop looks exactly like that. A refused connection (`7`) means that a packet reached the destination and nothing listens on the port, so the policy is not the cause.

Steps 2 and 3 use plain `kubectl`. The EndpointSlice of the Service lists the addresses of the pods behind it and whether each one is ready:

```sh
kubectl -n starfleet get endpointslices -l kubernetes.io/service-name=probe
kubectl -n starfleet get networkpolicy,ciliumnetworkpolicy
kubectl get ciliumclusterwidenetworkpolicy
```

If the EndpointSlice lists no ready address, the Service selects no ready pod, and no policy is involved. Do not forget the clusterwide policies: they have no namespace, so the namespaced list does not show them.

Before the faults, find the agent on the node of `probe`, which records the ingress drops:

```sh
NODE=$(kubectl -n starfleet get pod -l app=probe -o jsonpath='{.items[0].spec.nodeName}')
AGENT=$(kubectl -n kube-system get pod -l k8s-app=cilium --field-selector spec.nodeName=$NODE -o jsonpath='{.items[0].metadata.name}')
```

## Fault 1: a wrong port

The first fault is an allow rule for the right pod on the wrong port. Save this policy as `networkpolicy-allow-shuttle-to-probe.yaml`. It allows `shuttle` on port 8080 instead of 9898:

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

Apply it and send a request to the server:

```sh
kubectl apply -f networkpolicy-allow-shuttle-to-probe.yaml
kubectl -n starfleet exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
kubectl -n kube-system exec $AGENT -c cilium-agent -- hubble observe --verdict DROPPED --from-pod starfleet/shuttle --last 5
```

The request prints `000` after five seconds, which is a timeout. Hubble shows a `DROPPED` flow from `shuttle` to `probe` with the destination port 9898. The policy allows a different port, so the port in the flow is the clue. Change `8080` to `9898` in the file and apply it again; the request then prints `200`.

## Fault 2: a label that does not match

The second fault is a selector that matches no pod. If the policy says `app: shuttel`, no pod matches the `from` entry. The request times out, and Hubble shows the same drop as in the first fault, so the flow alone does not tell the two faults apart. The difference is in the policy. Compare the real labels with the `from` entry:

```sh
kubectl -n starfleet get pods --show-labels
kubectl -n starfleet get networkpolicy allow-shuttle-to-probe -o yaml
```

In the JSON of the dropped flow, `source.labels` lists the real labels of the client. A label in the policy that is not in that list is the cause.

## Fault 3: egress closed without DNS

The third fault is on the client side. A client with an egress policy that leaves out DNS cannot resolve names. `curl` then fails before it opens a connection to the server: it reports that it could not resolve the host, or it waits until the time limit ends. No flow to the destination appears, because the connection never starts. Hubble shows a dropped flow from the client to port 53 of the DNS pods instead:

```sh
kubectl -n kube-system exec $AGENT -c cilium-agent -- hubble observe --verdict DROPPED --port 53 --last 5
```

The DNS drop is recorded on the node of the client, because the egress policy of the client decides it. If the command shows nothing, run it in the agent of the client's node. The fix is an egress rule to the DNS pods on port 53.

## Rules for the method

Change one thing at a time and repeat the same request after each change. Keep the failing request as a one-line command, so you can run it again. Read the evidence before you edit: the exit code, the endpoint list and the flow each narrow the cause. When the cause is found, check that the request you expected to pass now shows `FORWARDED` in Hubble, and that the traffic you meant to block still shows `DROPPED`.

Delete the policy before you finish:

```sh
kubectl -n starfleet delete networkpolicy allow-shuttle-to-probe
```

## What you know now

Troubleshooting follows a fixed order from the exit code of the client to the Service endpoints, the policy objects, the endpoint list, the Hubble flows and DNS. A wrong port, a wrong label and a missing DNS rule leave different evidence: the port in the flow, the labels in the policy, and a drop to port 53. One change at a time keeps the cause clear.

## Common pitfalls

> [!WARNING]
> - **Editing policies before reading a flow.** You may fix a policy that was never the cause.
> - **Changing several policies at once.** You cannot tell which change helped.
> - **Forgetting the clusterwide policies.** `kubectl get networkpolicy` in a namespace does not list a CiliumClusterwideNetworkPolicy that selects its pods.
> - **Skipping the exit code.** A timeout and a refused connection point to different causes.
