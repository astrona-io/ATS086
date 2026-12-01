# Find A Dropped Flow With Hubble — Solution

You solve this lab by asking Hubble for dropped flows, saving one as evidence and then widening one policy rule. Keep `astrona submit --watch` running in a second terminal: it grades the lab again and again while you work and records nothing. Each check below turns green as you finish its task.

## Step 1: look at the starting state

```sh
kubectl -n starfleet-086-010-04-02 get pods -o wide --show-labels
kubectl -n starfleet-086-010-04-02 get cnp probe-ingress -o yaml
```

The policy selects the `probe` pods and admits pods with `app: shuttle` on TCP 9898. Every other client is in default deny for ingress to `probe`.

## Step 2: find the dropped flows (check `dropped-source`)

A policy drop on ingress is recorded by the Cilium agent on the node of the `probe` pod. Find that agent and ask Hubble for the policy verdicts that dropped traffic to `probe`:

```sh
NODE=$(kubectl -n starfleet-086-010-04-02 get pod -l app=probe -o jsonpath='{.items[0].spec.nodeName}')
AGENT=$(kubectl -n kube-system get pod -l k8s-app=cilium --field-selector spec.nodeName=$NODE -o jsonpath='{.items[0].metadata.name}')
kubectl -n kube-system exec $AGENT -c cilium-agent -- hubble observe --type policy-verdict --verdict DROPPED --to-pod starfleet-086-010-04-02/probe --last 20
```

Each line names a source pod, the `probe` pod as destination, port 9898 and `DROPPED`. Two sources appear: `outpost-086-010-04-02/drifter`, which must stay blocked, and `starfleet-086-010-04-02/tug`, the client from the report. The Hubble UI tab shows the same flows: open the namespace `starfleet-086-010-04-02` and the red lines from `tug` and `drifter` to `probe` are the drops.

## Step 3: save the evidence (checks `dropped-source` and `drop-flow-json`)

`-o json` prints one JSON object per flow, and `--from-pod` narrows the output to one source. Save the newest dropped flow from `tug` and write both keys into the ConfigMap:

```sh
FLOW=$(kubectl -n kube-system exec $AGENT -c cilium-agent -- hubble observe --type policy-verdict --verdict DROPPED --from-pod starfleet-086-010-04-02/tug -o json --last 1)
echo "$FLOW"
kubectl -n starfleet-086-010-04-02 create configmap hubble-findings --from-literal=dropped-source=tug --from-literal=drop-flow="$FLOW"
```

The JSON holds `"verdict": "DROPPED"`, a `source` with `"pod_name": "tug"` and a `destination` with the name of the `probe` pod.

## Step 4: admit tug (check `tug-allowed`)

Two entries in `fromEndpoints` are two alternatives: a client that matches either one is allowed. Save this as `ciliumnetworkpolicy-probe-ingress.yaml`:

```yaml
apiVersion: cilium.io/v2
kind: CiliumNetworkPolicy
metadata:
  name: probe-ingress
  namespace: starfleet-086-010-04-02
spec:
  endpointSelector:
    matchLabels:
      app: probe
  ingress:
  - fromEndpoints:
    - matchLabels:
        app: shuttle
    - matchLabels:
        app: tug
    toPorts:
    - ports:
      - port: "9898"
        protocol: TCP
```

Apply it and test the three clients:

```sh
kubectl apply -f ciliumnetworkpolicy-probe-ingress.yaml
kubectl -n starfleet-086-010-04-02 exec tug -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet-086-010-04-02:9898/healthz
kubectl -n starfleet-086-010-04-02 exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet-086-010-04-02:9898/healthz
kubectl -n outpost-086-010-04-02 exec drifter -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet-086-010-04-02:9898/healthz
```

The first two print `200`. The last prints `000` with exit code 28. Hubble now shows the flows from `tug` as `FORWARDED`:

```sh
kubectl -n kube-system exec $AGENT -c cilium-agent -- hubble observe --from-pod starfleet-086-010-04-02/tug --last 5
```

## Step 5: submit

When `astrona submit --watch` shows every check passing, stop it and run `astrona submit`. This grades the lab for real, ends the attempt and removes the lab.

## Common pitfalls

> [!WARNING]
> Do not put both labels in one `matchLabels`. That entry matches only a pod that has both `app: shuttle` and `app: tug`, which no pod can have.
>
> Do not answer `drifter`. It is dropped too, but by design: it lives in another namespace and must stay blocked.
>
> Do not save the plain text output as `drop-flow`. The task asks for the JSON that `-o json` prints.
>
> Do not query the agent on the client's node only. In a cluster with more nodes, the ingress drop is recorded on the node of the `probe` pod.
