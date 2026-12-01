# Gateway And Listener Status Conditions

A Gateway tells you what went wrong, if you know where to look. The controller writes a list of conditions on the Gateway, on each listener and on each route. In this part you learn what each condition means, which reasons belong to it, and how to use them to find a TLS fault fast.

## Three levels of status

Status lives in three places. Each place reports the faults that belong to it.

- The Gateway has its own conditions in `status.conditions`.
- Each listener has conditions in `status.listeners[]`.
- Each route has conditions for each parent Gateway in `status.parents[]`.

A fault shows at the level where it happens. A bad certificate shows on the listener. A bad backend shows on the route.

![Diagram: The three levels of Gateway API status](images/status-levels.svg)

The drawing shows the Gateway, listener and route status blocks, and the main condition that each level adds.

## The conditions

The same few condition types appear at every level:

- `Accepted` means that the controller understood the object and the configuration is valid.
- `Programmed` means that the controller applied the configuration to the proxy and the proxy is ready to serve.
- `ResolvedRefs` means that every reference was found and is allowed. On a listener, this covers the certificate Secret.
- `Conflicted` means that two listeners clash, for example on the same port, protocol and host name.

Some controllers add more conditions, such as `Ready`.

Each condition has three parts. The `status` is `True`, `False` or `Unknown`. The `reason` is one word, such as `InvalidCertificateRef`. The `message` is a sentence that explains the problem.

## A broken listener on purpose

The best way to learn the conditions is to break something and read the result. This Gateway points at a Secret that does not exist.

Save this as `gateway-bridge.yaml`:

```yaml
apiVersion: gateway.networking.k8s.io/v1
kind: Gateway
metadata:
  name: bridge
  namespace: starfleet
spec:
  gatewayClassName: eg
  listeners:
  - name: https
    protocol: HTTPS
    port: 443
    hostname: bridge.example.test
    tls:
      mode: Terminate
      certificateRefs:
      - kind: Secret
        name: missing-tls
    allowedRoutes:
      namespaces:
        from: Same
```

Apply it:

```sh
kubectl apply -f gateway-bridge.yaml
```

Then print the listener conditions, one per line:

```sh
kubectl -n starfleet get gateway bridge -o jsonpath='{range .status.listeners[0].conditions[*]}{.type}={.status} {.reason}{"\n"}{end}'
```

The listener shows `ResolvedRefs=False` with the reason `InvalidCertificateRef`, because the Secret `missing-tls` does not exist. The Gateway can show `Programmed=False` at the same time, because a listener without a certificate cannot serve.

To repair it, change `missing-tls` back to `bridge-tls` in the file and apply it again. Read the conditions again after a few seconds. `ResolvedRefs` turns `True`.

## Common reasons

You will meet the same reasons again and again. This table lists the ones that matter for TLS:

| Reason | Where | Meaning |
| --- | --- | --- |
| `InvalidCertificateRef` | listener `ResolvedRefs` | The Secret is missing or has no valid certificate |
| `RefNotPermitted` | listener `ResolvedRefs` | The Secret is in another namespace and no ReferenceGrant allows it |
| `HostnameConflict` | listener `Conflicted` | Two listeners claim the same host name and port |
| `UnsupportedProtocol` | listener `Accepted` | The controller does not support the protocol |
| `NoMatchingListenerHostname` | route `Accepted` | The host names of the route do not overlap with any listener host name |

The reason is a short word to search for. The message next to it holds the detail, such as the name of the missing object.

## Attached routes and supported kinds

Listener status holds two more fields that help with routes. `attachedRoutes` counts the routes that attached to the listener. `supportedKinds` lists the route kinds that the listener accepts. An HTTPS listener supports `HTTPRoute`.

Print the count:

```sh
kubectl -n starfleet get gateway bridge -o jsonpath='{.status.listeners[0].attachedRoutes}{"\n"}'
```

If the count is `0` after you created a route, the route did not attach. The conditions on the route say why.

## A fixed order for reading status

A fixed order saves time. Read the Gateway conditions `Accepted` and `Programmed` first. If one of them is `False`, read the listener conditions. Then read the route conditions `Accepted` and `ResolvedRefs`. Open the proxy log only after that. The status almost always names the fault already.

Status has three levels: Gateway, listener and route. `Accepted` checks the object, `ResolvedRefs` checks references such as certificates, and `Programmed` checks that the proxy is ready. Reasons such as `InvalidCertificateRef` and `RefNotPermitted` name the common TLS faults. The last piece of the picture is who may attach routes to a listener at all.

## Common pitfalls

> [!WARNING]
> - **Reading only the Gateway conditions.** A listener can fail while the Gateway still shows `Accepted`.
> - **Reading the status right after a fix.** The controller updates status after it reconciles, so wait a few seconds and read it again.
> - **Ignoring the `message`.** The reason is short, and the message names the object that is wrong.
