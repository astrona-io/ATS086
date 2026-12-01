---
draft: true
exam_objectives:
- Securing Traffic with Network Policies
---
# Hubble Flows And Verdicts

The endpoint list says whether a pod is isolated. It does not say which connection was blocked. Hubble records each flow with its verdict, so you can see the dropped connection itself. This part shows how to read flows with the `hubble` command and how to place the question on the right node.

## Where the flows are recorded

Each Cilium agent keeps the flows that pass through its node. The `hubble` command is included in the agent container and reads those flows through a local socket. For an ingress policy, the decision happens on the node of the destination pod, so the drop appears in the flows of that node.

<!-- astrona:playground:renew -->

Create a default deny policy and a failed request first. Save this as `default-deny-ingress.yaml`:

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: default-deny-ingress
  namespace: starfleet
spec:
  podSelector: {}
  policyTypes:
  - Ingress
```

```sh
kubectl apply -f default-deny-ingress.yaml
kubectl -n starfleet exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
```

The request prints `000`. Next, find the node of the `probe` pod, and the agent on that node.

```sh
kubectl -n starfleet get pod -l app=probe -o jsonpath='{.items[0].spec.nodeName}{"\n"}'
kubectl -n kube-system get pods -l k8s-app=cilium -o wide
```

Match the node name with the `NODE` column and note the name of the agent pod.

## Observing drops

Use the agent pod name in place of `<AGENT>` below.

```sh
kubectl -n kube-system exec <AGENT> -c cilium-agent -- hubble observe --namespace starfleet --verdict DROPPED --last 10
```

Each line shows a time, the source pod, an arrow, the destination pod with its port, the flow type, and the verdict. A drop by policy shows the verdict `DROPPED` and the reason `Policy denied`. The source is `starfleet/shuttle` and the destination is `starfleet/probe-...:9898`.

## Useful filters

| Option | What it does |
| --- | --- |
| `--verdict DROPPED` or `FORWARDED` | Shows one verdict |
| `--from-pod starfleet/shuttle` | Shows flows from one pod |
| `--to-pod starfleet/probe-...` | Shows flows to one pod |
| `--port 9898` | Shows flows to one port |
| `--follow` | Keeps the command running and prints new flows |
| `--last 20` | Shows the latest 20 flows |

Run the request in a second terminal while `--follow` runs in the first. The flow appears at once, and you see the drop as it happens.

## Reading a forwarded flow

Add an allow policy for `shuttle` and repeat the request. The flow now shows the verdict `FORWARDED`. The same command with `--verdict FORWARDED` is a good check after you fix a policy: it proves that the request that you expected to pass was recorded as allowed.

## What Hubble does not show

Hubble shows what Cilium saw. If a request never leaves the client pod, for example because the name does not resolve, no flow to the destination exists. If the packet is dropped by something other than Cilium, such as a node firewall, Hubble has no flow. A missing flow is therefore also information: look at DNS and at the node network.

## What you know now

Hubble records the verdict of every flow. A policy drop appears as `DROPPED` with the reason `Policy denied`, on the node of the destination for ingress. Filters narrow the output by verdict, pod and port. A missing flow points away from policy.

## Common pitfalls

> [!WARNING]
> - **Running `hubble observe` on the node of the client.** The ingress drop is recorded on the destination node.
> - **Reading old flows.** Use `--last` or `--follow` to see the request you just made.
> - **Looking for flows with no filter.** The output is long, so filter by namespace and verdict.
