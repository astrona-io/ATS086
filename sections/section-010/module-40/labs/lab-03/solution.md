# Restore Default Policy Enforcement — Solution

You solve this lab by changing one Cilium setting and restarting the agents. Keep `astrona submit --watch` running in a second terminal: it grades the lab again and again while you work and records nothing. Each check below turns green as you finish its task.

## Step 1: look at the starting state

Prove that the policy is ignored:

```sh
kubectl -n starfleet-086-010-04-03 get cnp probe-from-shuttle -o yaml
kubectl -n outpost-086-010-04-03 exec drifter -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet-086-010-04-03:9898/healthz
```

The policy selects `probe` and admits `shuttle`, yet `drifter` gets `200`. A correct policy that has no effect points to the enforcement mode.

## Step 2: read the enforcement mode (check `enforcement-default`)

Cilium has three enforcement modes:

- `default`: a pod is in default deny for a direction only when a policy selects it for that direction.
- `always`: every pod is in default deny, also without a policy.
- `never`: Cilium enforces no policy at all.

The setting lives in the key `enable-policy` of the ConfigMap `cilium-config`:

```sh
kubectl -n kube-system get configmap cilium-config -o jsonpath='{.data.enable-policy}{"\n"}'
```

It prints `never`.

## Step 3: change the mode and restart the agents (check `enforcement-default`)

The agents read `cilium-config` when they start, so change the key and then restart the DaemonSet:

```sh
kubectl -n kube-system patch configmap cilium-config --type merge -p '{"data":{"enable-policy":"default"}}'
kubectl -n kube-system rollout restart daemonset/cilium
kubectl -n kube-system rollout status daemonset/cilium --timeout=300s
```

With Helm, the same setting is the value `policyEnforcementMode`. A later `helm upgrade` with the old value would set the ConfigMap back to `never`.

## Step 4: test both clients (checks `drifter-dropped` and `shuttle-allowed`)

```sh
kubectl -n outpost-086-010-04-03 exec drifter -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet-086-010-04-03:9898/healthz
kubectl -n starfleet-086-010-04-03 exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet-086-010-04-03:9898/healthz
```

The first command prints `000` with exit code 28. The second prints `200`.

## Step 5: check nothing else changed (check `policy-unchanged`)

```sh
kubectl get networkpolicy,ciliumnetworkpolicy -A
kubectl get ciliumclusterwidenetworkpolicy
```

The only policy is `probe-from-shuttle`.

## Step 6: submit

When `astrona submit --watch` shows every check passing, stop it and run `astrona submit`. This grades the lab for real, ends the attempt and removes the lab.

## Common pitfalls

> [!WARNING]
> Do not stop after the patch. The running agents keep the old mode until they restart.
>
> Do not choose `always`. Then every pod is in default deny, so `shuttle` loses DNS and every other pod in the cluster loses the traffic that no rule allows.
>
> Do not add a deny policy for `drifter`. With the mode `never`, Cilium ignores it as well.
