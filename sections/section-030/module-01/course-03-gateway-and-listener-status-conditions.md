---
draft: true
exam_objectives:
- Managing TLS Certificates for Gateway API
---
# Gateway And Listener Status Conditions

A Gateway object tells you what went wrong, if you know where to read. The Gateway API controller writes a list of conditions on the Gateway, on each listener and on each route. This part explains each condition, its reasons, and how to use them to find a TLS fault in minutes.

## Three levels of status

The Gateway has conditions of its own, in `status.conditions`. Each listener has conditions in `status.listeners[]`. Each route has conditions per parent Gateway in `status.parents[]`. A fault shows at the level where it happens, so a bad certificate shows on the listener and a bad backend shows on the route.

## The conditions

- `Accepted` says that the controller understood the object and the configuration is valid.
- `Programmed` says that the configuration was applied to the proxy and is ready to serve.
- `ResolvedRefs` says that every reference of the listener, such as a certificate Secret, was found and is allowed.
- `Conflicted` says that two listeners clash, for example on the same port, protocol and host name.
- `Ready` is an extra condition that some controllers add.

Each condition has `status` (`True`, `False` or `Unknown`), a `reason` in one word and a `message` that explains it.

## Reading them

Save this Gateway as `gateway-bridge.yaml`. It uses a Secret that does not exist, on purpose.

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

<!-- astrona:playground:renew -->

Apply it:

```sh
kubectl apply -f gateway-bridge.yaml
```

Then read the listener conditions.

```sh
kubectl -n starfleet get gateway bridge -o jsonpath='{range .status.listeners[0].conditions[*]}{.type}={.status} {.reason}{"\n"}{end}'
```

The listener shows `ResolvedRefs=False` with the reason `InvalidCertificateRef`, because the Secret `missing-tls` does not exist. The Gateway can show `Programmed=False` at the same time, because a listener without a certificate cannot serve.

## Common reasons

| Reason | Where | Meaning |
| --- | --- | --- |
| `InvalidCertificateRef` | listener `ResolvedRefs` | The Secret is missing or has no valid certificate |
| `RefNotPermitted` | listener `ResolvedRefs` | The Secret is in another namespace and no ReferenceGrant allows it |
| `HostnameConflict` | listener `Conflicted` | Two listeners claim the same host name and port |
| `UnsupportedProtocol` | listener `Accepted` | The controller does not support the protocol |
| `NoMatchingListenerHostname` | route `Accepted` | The route host names do not overlap with any listener host name |

A reason is a short word to search for, and the message beside it holds the detail.

## Attached routes and supported kinds

Each listener status has `attachedRoutes`, the number of routes that attached to it, and `supportedKinds`, the route kinds that the listener accepts. An HTTPS listener supports `HTTPRoute`. A value of `0` in `attachedRoutes` after you created a route means the route did not attach, and the route's own conditions say why.

```sh
kubectl -n starfleet get gateway bridge -o jsonpath='{.status.listeners[0].attachedRoutes}{"\n"}'
```

## A fixed workflow

Read the Gateway `Accepted` and `Programmed` conditions first. If one is false, read the listener conditions. Then read the route `Accepted` and `ResolvedRefs`. Only then look at the proxy log. The status almost always names the fault already.

## What you know now

Status has three levels: Gateway, listener and route. `Accepted` checks the object, `ResolvedRefs` checks references such as certificates, and `Programmed` checks that the proxy is ready. Reasons like `InvalidCertificateRef` and `RefNotPermitted` name the common TLS faults.

## Common pitfalls

> [!WARNING]
> - **Reading only the Gateway conditions.** A listener fault can leave the Gateway as `Accepted` and still serve nothing on that listener.
> - **Fixing the Secret and not waiting.** The controller updates the status after it reconciles, so read it again.
> - **Ignoring `message`.** The reason is short, and the message names the object that is wrong.
