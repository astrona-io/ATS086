# Lock Down A Namespace With A Clusterwide Deny Policy — Solution

You solve this lab with one CiliumClusterwideNetworkPolicy that combines allow rules and deny rules. Keep `astrona submit --watch` running in a second terminal: it grades the lab again and again while you work and records nothing. Each check below turns green as you finish its task.

## Step 1: look at the starting state

Check the namespaces and labels, and that no policy exists yet:

```sh
kubectl -n starfleet-086-010-03-02 get pods --show-labels
kubectl -n outpost-086-010-03-02 get pods --show-labels
kubectl get networkpolicy,ciliumnetworkpolicy -A
kubectl get ciliumclusterwidenetworkpolicy
```

Without a policy, `drifter` reaches the `probe` Service:

```sh
kubectl -n outpost-086-010-03-02 exec drifter -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet-086-010-03-02:9898/healthz
```

The command prints `200`.

## Step 2: select the namespace (check `lockdown-policy`)

A CiliumClusterwideNetworkPolicy has no namespace. Its `endpointSelector` sees pods in every namespace, so it must name the namespace with the label `k8s:io.kubernetes.pod.namespace`. Cilium adds this label to every pod it manages. An empty selector would select every pod in the cluster, including `kube-system`.

The policy needs all four sections. A deny rule wins over every allow rule, in any policy. But as soon as a policy selects a pod for a direction, that pod is in default deny for that direction, also when the policy has only deny rules. The `ingress` and `egress` allow rules keep the rest of the traffic open.

## Step 3: deny the other namespace (check `outpost-denied`)

The `ingressDeny` rule names the pods of `outpost-086-010-03-02` by their namespace label.

## Step 4: allow the rest of the cluster (check `cluster-allowed`)

The `ingress` rule allows the `cluster` entity: every pod and node of this cluster, including the node itself, which the kubelet uses for health checks. The `drifter` pod belongs to `cluster` too, but the deny rule wins.

## Step 5: deny the world (check `world-denied`)

The `egressDeny` rule names the `world` entity, which is every address outside the cluster. The `egress` rule allows the `all` entity, so DNS and traffic inside the cluster keep working. The deny rule takes the world out of it.

Save the whole policy as `ciliumclusterwidenetworkpolicy-starfleet-lockdown.yaml`:

```yaml
apiVersion: cilium.io/v2
kind: CiliumClusterwideNetworkPolicy
metadata:
  name: starfleet-lockdown
spec:
  endpointSelector:
    matchLabels:
      k8s:io.kubernetes.pod.namespace: starfleet-086-010-03-02
  ingressDeny:
  - fromEndpoints:
    - matchLabels:
        k8s:io.kubernetes.pod.namespace: outpost-086-010-03-02
  ingress:
  - fromEntities:
    - cluster
  egressDeny:
  - toEntities:
    - world
  egress:
  - toEntities:
    - all
```

Apply it:

```sh
kubectl apply -f ciliumclusterwidenetworkpolicy-starfleet-lockdown.yaml
kubectl get ccnp starfleet-lockdown
```

## Step 6: test every path

```sh
kubectl -n outpost-086-010-03-02 exec drifter -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet-086-010-03-02:9898/healthz
kubectl -n starfleet-086-010-03-02 exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet-086-010-03-02:9898/healthz
kubectl -n starfleet-086-010-03-02 exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://1.1.1.1/
```

The first command prints `000` and curl ends with exit code 28, a timeout. The second prints `200`. The third prints `000` with exit code 28, because Cilium drops the packets to the outside address.

The `drifter` pod itself still works. It is not selected by the policy, so its own egress is open. The grader proves this with a request from `drifter` to the API server address of the `kubernetes` Service.

## Step 7: submit

When `astrona submit --watch` shows every check passing, stop it and run `astrona submit`. This grades the lab for real, ends the attempt and removes the lab.

## Common pitfalls

> [!WARNING]
> Do not leave out the `ingress` allow rule. A policy with only `ingressDeny` still puts the `probe` pods into default deny for ingress, and `shuttle` times out too.
>
> Do not use `endpointSelector: {}`. In a clusterwide policy it selects every pod in the cluster, including CoreDNS in `kube-system`.
>
> Do not deny `cluster` or `all` in `egressDeny`. A deny rule wins, so the pods lose DNS and every connection inside the cluster.
>
> Do not create a CiliumNetworkPolicy or a NetworkPolicy in `outpost-086-010-03-02` to block `drifter`. The task asks for the block at the receiving namespace.
