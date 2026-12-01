# Enforcement Modes, Endpoints And Identities

To find out why a connection fails, you must know what the Cilium agent holds for each pod: an endpoint, an identity and a policy state. Above all of them sits one cluster setting, the enforcement mode. This page shows how to read each of them, because every later check starts here.

## Enforcement modes

The policy enforcement mode decides which pods are in default deny. It has three values:

| Mode | What it does |
| --- | --- |
| `default` | A pod is in default deny for a direction only when a policy selects it for that direction. This matches Kubernetes and is the default. |
| `always` | Every pod is in default deny in both directions, also without a policy. Traffic passes only when a policy allows it. |
| `never` | Cilium enforces no policy. Policies are accepted and ignored. |

The mode is stored in the key `enable-policy` of the ConfigMap `cilium-config` in `kube-system`. The Helm value `policyEnforcementMode` writes that key. Read it:

```sh
kubectl -n kube-system get configmap cilium-config -o jsonpath='{.data.enable-policy}{"\n"}'
```

The playground prints `default`. The agents read the ConfigMap when they start. To change the mode, change the key and restart the agents:

```sh
kubectl -n kube-system patch configmap cilium-config --type merge -p '{"data":{"enable-policy":"default"}}'
kubectl -n kube-system rollout restart daemonset/cilium
kubectl -n kube-system rollout status daemonset/cilium --timeout=300s
```

When a correct policy has no effect at all, check this key first: `never` makes every policy useless. In the `always` mode, a new pod without a policy cannot even resolve names, which is useful in a strict cluster and a surprise in a test cluster. If Cilium was installed with Helm, set the Helm value too, or the next `helm upgrade` writes the old mode back.

## Endpoints

Cilium creates an endpoint for every pod it manages. The endpoint holds the labels, the identity and the policy state of the pod. Each agent lists only the endpoints of its own node, so first find the agent on the node of `probe`:

```sh
NODE=$(kubectl -n starfleet get pod -l app=probe -o jsonpath='{.items[0].spec.nodeName}')
AGENT=$(kubectl -n kube-system get pod -l k8s-app=cilium --field-selector spec.nodeName=$NODE -o jsonpath='{.items[0].metadata.name}')
kubectl -n kube-system exec $AGENT -c cilium-agent -- cilium-dbg endpoint list
```

Each row is one endpoint. The columns show the endpoint id, whether policy is enforced for ingress and for egress (`Enabled` or `Disabled`), the identity, the labels and the IP address. `Disabled` in the ingress column means no policy puts that pod into default deny for ingress.

The same data is in the Kubernetes API as CiliumEndpoint objects, named after the pods. The `status.id` field is the endpoint id that `cilium-dbg` commands need:

```sh
kubectl -n starfleet get ciliumendpoints
kubectl -n starfleet get ciliumendpoint shuttle -o jsonpath='{.status.id}{"\n"}'
```

## Identities

Cilium does not compare IP addresses in policy rules. It gives each distinct set of labels one numeric identity, and the datapath compares identities. Pods with the same labels in the same namespace share an identity. When the labels of a pod change, its identity changes.

```sh
kubectl get ciliumidentities
```

The labels of each identity include the namespace, so `app: shuttle` in `starfleet` and `app: shuttle` in `outpost` are two different identities.

## Policy state of an endpoint

Apply a default deny policy and read the endpoint list again. Save this as `default-deny-ingress.yaml`:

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
kubectl -n kube-system exec $AGENT -c cilium-agent -- cilium-dbg endpoint list
```

The ingress column now shows `Enabled` for the pods of `starfleet` on that node. This is the fastest way to prove that a policy selects a pod. If the column stays `Disabled`, the selector matches no pod on that node, so check the labels and the namespace. Delete the policy before you continue:

```sh
kubectl delete -f default-deny-ingress.yaml
```

## What you know now

The enforcement mode decides which pods are in default deny without a policy; it lives in the key `enable-policy` and needs an agent restart. Every pod has an endpoint with an id, an identity and a policy state per direction. Rules compare identities that come from labels and the namespace. The endpoint list on the pod's node proves whether a policy selects a pod.

## Common pitfalls

> [!WARNING]
> - **Changing `enable-policy` without restarting the agents.** The running agents keep the old mode.
> - **Reading the endpoint list of the wrong node.** Each agent lists only its own endpoints.
> - **Forgetting that `always` puts pods without policies into default deny.** New pods then lose all traffic, DNS included.
