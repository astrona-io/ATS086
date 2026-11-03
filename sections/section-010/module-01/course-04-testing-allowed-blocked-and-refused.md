---
draft: true
exam_objectives:
- Securing Traffic with Network Policies
---
# Testing Allowed, Blocked And Refused

A policy that you have not tested is a guess. Testing a policy means sending real requests and reading how they fail, because a failed request can mean three different things. This part teaches how to tell them apart with the exit code of `curl`, so a test gives a clear answer.

## Three results for one request

A client that sends a TCP connection request to a pod can see one of three results.

- The server answers. For HTTP this is a status code such as `200`, `403` or `404`. The packets reached the pod.
- The server host sends a reset. The client sees "connection refused". The packet reached the pod, but no process listens on that port.
- Nothing answers. The client waits until its time limit ends. A network policy that drops the packet looks like this, and so does a wrong IP address or a pod that is not running.

A drop by a network plugin gives no signal on purpose. That is why a blocked connection is always a timeout and never a refusal.

## Reading the exit code

The command `curl` returns an exit code that says which of the three results happened. Exit code `0` means the request completed, `7` means the connection failed or was refused, and `28` means the time limit ended. The option `-m 5` sets the time limit, and `-w` prints the HTTP status. The `-w` status is `000` when no HTTP response arrived.

Start from a clean state. Delete any policies from the earlier parts and check the three results without a policy first.

<!-- astrona:playground:renew -->

```sh
kubectl -n starfleet delete networkpolicy --all
kubectl -n starfleet exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz; echo "exit=$?"
kubectl -n starfleet exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9999/healthz; echo "exit=$?"
```

The first request prints `200` and `exit=0`. The second request goes to a port where nothing listens, and the connection is refused at once, so the status is `000` and the exit code is `7`. Because the exit code goes through `kubectl exec`, `echo "exit=$?"` shows the exit code of the whole command.

Now save a default deny policy as `default-deny-ingress.yaml`:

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

Apply it and send the same two requests.

```sh
kubectl apply -f default-deny-ingress.yaml
kubectl -n starfleet exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz; echo "exit=$?"
kubectl -n starfleet exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9999/healthz; echo "exit=$?"
```

Both requests now wait five seconds and end with exit code `28`. The packet to the closed port 9999 is dropped before it reaches the pod, so there is no refusal. This is useful: with a default deny in place, a refusal (exit code `7`) means that the policy allowed the packet and the application is the problem. A timeout (exit code `28`) means that something dropped it, and the policy is one of the suspects.

## A test matrix

A good test has a matrix: each client that must succeed, and each client that must fail, against each port. For the namespace in this module, the matrix is small. Write it down before you apply the policy, and run it before and after.

| Client | Target | Expected |
| --- | --- | --- |
| `shuttle` | `probe` on 9898 | `200` |
| `drifter` | `probe` on 9898 | timeout, exit code 28 |
| `shuttle` | `probe` on 9999 | timeout, exit code 28 |

A short shell function keeps the checks readable. Save it in a file and load it into the shell.

```sh
check_request() {
  kubectl -n "$1" exec "$2" -- curl -s -m 5 -o /dev/null -w '%{http_code}' "$3"
  echo " exit=$?"
}
```

The arguments are the namespace of the client, the client pod and the URL. Run `check_request starfleet shuttle http://probe.starfleet:9898/healthz` and read the status and the exit code on one line.

## Test from the right place

A request from your workstation does not test a pod policy, because it does not start from a pod. The request must start inside the cluster, from a pod that has the labels you want to test. If no client pod exists for a case, create a short-lived pod with the labels you need:

```sh
kubectl -n outpost run tester --rm -it --restart=Never --labels app=shuttle --image=curlimages/curl:8.22.0 -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet:9898/healthz
```

This pod has the label `app: shuttle` but runs in `outpost`. A rule that uses only a `podSelector` matches pods of its own namespace, so the request is blocked. The result shows why the namespace matters in a selector.

## What you know now

A request can succeed, be refused or time out. A policy drop is always a timeout, shown by exit code `28` and the status `000`. A refusal, with exit code `7`, proves the packet reached the pod. A good test sends requests from clients that must succeed and from clients that must fail, from inside the cluster, with the labels the policy uses.

## Common pitfalls

> [!WARNING]
> - **Reading every timeout as a policy block.** A pod that is not ready or a Service without endpoints looks the same, so check the pods and the endpoints.
> - **Testing only the allowed path.** A policy that allows too much also passes that test.
> - **Testing from the workstation.** A request that does not start in a pod does not pass through the pod policy.
