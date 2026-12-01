# Test A Policy In Audit Mode — Solution

You solve this lab by switching one endpoint into audit mode before you apply the policy. Keep `astrona submit --watch` running in a second terminal: it grades the lab again and again while you work and records nothing. Each check below turns green as you finish its task.

## Step 1: find the endpoint of the probe pod

Cilium gives every pod it manages an endpoint with a numeric id. The CiliumEndpoint object has the same name as the pod and holds the id. The agent on the node of the pod manages the endpoint:

```sh
PROBE=$(kubectl -n starfleet-086-010-04-04 get pod -l app=probe -o jsonpath='{.items[0].metadata.name}')
NODE=$(kubectl -n starfleet-086-010-04-04 get pod $PROBE -o jsonpath='{.spec.nodeName}')
AGENT=$(kubectl -n kube-system get pod -l k8s-app=cilium --field-selector spec.nodeName=$NODE -o jsonpath='{.items[0].metadata.name}')
ID=$(kubectl -n starfleet-086-010-04-04 get ciliumendpoint $PROBE -o jsonpath='{.status.id}')
echo $PROBE $NODE $AGENT $ID
```

## Step 2: enable audit mode on the endpoint (check `audit-enabled`)

In audit mode, Cilium checks every packet against the policy but forwards the packets that a policy would drop, and reports them with the verdict `AUDIT`:

```sh
kubectl -n kube-system exec $AGENT -c cilium-agent -- cilium-dbg endpoint config $ID PolicyAuditMode=Enabled
kubectl -n kube-system exec $AGENT -c cilium-agent -- cilium-dbg endpoint get $ID -o jsonpath='{[*].spec.options.PolicyAuditMode}'
```

The second command prints `Enabled`. This endpoint setting is lost when the agent restarts. To audit every endpoint on every node, set `policy-audit-mode: "true"` in `cilium-config` (the Helm value `policyAuditMode`) and restart the agents; the task asks for one endpoint only.

## Step 3: create the policy (check `policy-created`)

Save this as `ciliumnetworkpolicy-probe-ingress.yaml`:

```yaml
apiVersion: cilium.io/v2
kind: CiliumNetworkPolicy
metadata:
  name: probe-ingress
  namespace: starfleet-086-010-04-04
spec:
  endpointSelector:
    matchLabels:
      app: probe
  ingress:
  - fromEndpoints:
    - matchLabels:
        app: shuttle
    toPorts:
    - ports:
      - port: "9898"
        protocol: TCP
```

Apply it and test `shuttle`:

```sh
kubectl apply -f ciliumnetworkpolicy-probe-ingress.yaml
kubectl -n starfleet-086-010-04-04 exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet-086-010-04-04:9898/healthz
```

The request prints `200`.

## Step 4: read the audited flows (check `drifter-audited`)

```sh
kubectl -n outpost-086-010-04-04 exec drifter -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet-086-010-04-04:9898/healthz
kubectl -n kube-system exec $AGENT -c cilium-agent -- hubble observe --verdict AUDIT --from-pod outpost-086-010-04-04/drifter --last 5
```

`drifter` still gets `200`, and Hubble lists its flows to `probe` with the verdict `AUDIT`: the policy would drop them. The flows from `shuttle` show `FORWARDED`, because the policy allows them. When the list of `AUDIT` flows holds only traffic you want to block, switch audit mode off with `PolicyAuditMode=Disabled` and the policy starts to drop.

## Step 5: submit

When `astrona submit --watch` shows every check passing, stop it and run `astrona submit`. This grades the lab for real, ends the attempt and removes the lab.

## Common pitfalls

> [!WARNING]
> Do not run `cilium-dbg endpoint config` in an agent on another node. Each agent knows only the endpoints on its own node.
>
> Do not apply the policy first and enable audit mode later. In between, the policy drops `drifter`.
>
> Do not restart the Cilium agents after step 2. The endpoint setting does not survive a restart.
>
> Do not set `policy-audit-mode` in `cilium-config`. The task asks for audit mode on the `probe` endpoint only.
