# Hubble Flows And Verdicts

The endpoint list says whether a pod is in default deny. It does not say which connection was blocked. Hubble records each flow with its verdict, so you can see the dropped connection itself. This page shows how to read flows with the `hubble` command, how to ask the right node, and how the Hubble UI shows the same flows.

## Where the flows are recorded

The eBPF programs of the Cilium agent see every packet on their node and the verdict for it. Hubble runs inside each agent and keeps the recent flows of that node in memory. The `hubble` command is part of the agent container and reads those flows through a local socket. Hubble Relay asks every agent for its flows and combines them, and Hubble UI shows the flows that Relay delivers.

![Diagram: the eBPF datapath on the node of probe passes each verdict to Hubble in the agent; hubble observe run inside that agent reads it, Hubble Relay collects the flows of every node and Hubble UI shows them, so both views show the same flows](images/hubble-flow-path.svg)

For an ingress policy, the decision happens on the node of the destination pod, so the drop appears in the flows of that node.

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

The request prints `000`. Now find the agent on the node of the `probe` pod:

```sh
NODE=$(kubectl -n starfleet get pod -l app=probe -o jsonpath='{.items[0].spec.nodeName}')
AGENT=$(kubectl -n kube-system get pod -l k8s-app=cilium --field-selector spec.nodeName=$NODE -o jsonpath='{.items[0].metadata.name}')
```

## Observe drops

```sh
kubectl -n kube-system exec $AGENT -c cilium-agent -- hubble observe --verdict DROPPED --to-pod starfleet/probe --last 10
```

Each line shows a time, the source pod, an arrow, the destination pod with its port, and the verdict. A drop by policy shows `DROPPED` with the reason `Policy denied`. The source is `starfleet/shuttle` and the destination is the `probe` pod on port 9898. `--to-pod starfleet/probe` matches every pod whose name starts with `probe` in `starfleet`, so the random suffix of the Deployment's pod does not matter.

## Filters

| Option | What it does |
| --- | --- |
| `--verdict DROPPED` | Shows one verdict; other values are `FORWARDED` and `AUDIT` |
| `--from-pod starfleet/shuttle` | Shows flows from pods whose name starts with this |
| `--to-pod starfleet/probe` | Shows flows to pods whose name starts with this |
| `--namespace starfleet` | Shows flows from or to one namespace |
| `--port 9898` | Shows flows from or to one port |
| `--type policy-verdict` | Shows only the events in which a policy decided, one per new connection |
| `--type drop` | Shows only dropped packets |
| `-o json` | Prints each flow as one JSON object |
| `--last 20` | Shows the newest 20 matching flows |
| `--follow` | Keeps running and prints new flows as they happen |

Filters combine: every filter must match. Run a request in a second terminal while `--follow` runs in the first, and the flow appears at once.

## Read a flow as JSON

`--type policy-verdict` shows one event per connection that a policy decided, which is easier to read than every dropped packet. `-o json` prints the full record:

```sh
kubectl -n kube-system exec $AGENT -c cilium-agent -- hubble observe --type policy-verdict --verdict DROPPED --from-pod starfleet/shuttle -o json --last 1
```

The JSON holds the fields `verdict` (here `DROPPED`), `event_type`, `source` and `destination` with `namespace`, `pod_name` and `labels`, and the ports under `l4`. JSON is the format to save as evidence or to read with a script.

## Read a forwarded flow

Add an allow policy for `shuttle` and repeat the request. The flow now shows `FORWARDED`. The same command with `--verdict FORWARDED --from-pod starfleet/shuttle` is a good check after a fix: it proves that the request you expected to pass was recorded as allowed.

## The Hubble UI

The Hubble UI tab shows the same flows as `hubble observe`, collected from every node by Hubble Relay. Choose the namespace `starfleet`. The page draws the pods as boxes and each connection as a line, and lists the flows below with their source, destination, port and verdict. Dropped flows are marked in red. The UI is a good place to see the whole picture at once; `hubble observe` is the place to filter precisely, to save JSON and to work in a script.

## What Hubble does not show

Hubble shows what Cilium saw. If a request never leaves the client pod, for example because the name does not resolve, no flow to the destination exists. If something other than Cilium drops the packet, such as a firewall outside the node, Hubble has no drop either. A missing flow is therefore information too: look at DNS and at the network outside the cluster.

Delete the policies you created before you continue:

```sh
kubectl -n starfleet delete networkpolicy --all
```

## What you know now

Hubble in each agent records the verdict of every flow on its node, and Hubble Relay and Hubble UI show the flows of all nodes. A policy drop appears as `DROPPED` with the reason `Policy denied`, on the node of the destination for ingress. Filters narrow the output by verdict, pod, port and event type, and `-o json` prints the full record.

## Common pitfalls

> [!WARNING]
> - **Running `hubble observe` in the agent on the client's node only.** The ingress drop is recorded on the node of the destination.
> - **Reading old flows.** Use `--last` or `--follow` to see the request you just made.
> - **Running it with no filter.** The output is long, so filter by pod, verdict and type.
