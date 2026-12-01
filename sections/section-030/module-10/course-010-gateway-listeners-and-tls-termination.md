# Gateway Listeners And TLS Termination

A Gateway describes an entry point into the cluster. It does not carry traffic by itself. A controller reads the Gateway and builds a proxy that listens on the ports you ask for. In this part you learn which objects take part, which fields control TLS, and how a route finds its listener.

## The objects

The Gateway API splits an entry point into several objects. Each object belongs to a different role.

- A **GatewayClass** is a cluster-wide object. It names a controller in the field `spec.controllerName`. For Envoy Gateway, the value is `gateway.envoyproxy.io/gatewayclass-controller`.
- A **Gateway** belongs to a class through `spec.gatewayClassName`. It holds a list of listeners.
- A **listener** is one entry in that list. It has a name, a protocol, a port and, for HTTPS, the TLS settings.
- A **route**, such as an HTTPRoute, belongs to an application. It points at a Gateway with `parentRefs` and at Services with `backendRefs`.

This split lets a platform team own the Gateway and its certificates. Application teams own the routes. The listener field `allowedRoutes` decides which namespaces may attach routes. By default, only routes in the namespace of the Gateway may attach.

When you create a Gateway, Envoy Gateway starts an Envoy proxy Deployment and a Service for it in the namespace `envoy-gateway-system`. The Service has the labels `gateway.envoyproxy.io/owning-gateway-name` and `gateway.envoyproxy.io/owning-gateway-namespace`. You use these labels to find it.

## An HTTPS listener

With the roles clear, you can write the Gateway. This one has a single HTTPS listener for the host `bridge.example.test`. It uses the certificate in the Secret `bridge-tls`.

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
        name: bridge-tls
    allowedRoutes:
      namespaces:
        from: Same
```

Apply it:

```sh
kubectl apply -f gateway-bridge.yaml
```

Then check that the controller accepted it:

```sh
kubectl -n starfleet get gateway bridge
```

The `CLASS` column shows `eg`. The `PROGRAMMED` column turns `True` once the proxy is ready to serve.

Each field in the listener has one job:

- `protocol: HTTPS` tells the controller to expect TLS, with HTTP inside it.
- `port` is the port that the listener opens.
- `hostname` limits the listener to one name. The proxy compares it with the server name that the client sends at the start of the TLS handshake. This name is called the SNI (Server Name Indication).
- `tls.mode: Terminate` makes the proxy end the TLS session. `Terminate` is the default mode.
- `tls.certificateRefs` lists the Secrets that hold the certificate and the private key.

## Terminate and Passthrough

A listener has two TLS modes. In `Terminate` mode, the proxy holds the private key. It decrypts the traffic, reads the HTTP request and can route by path, header or method. The hop from the proxy to the backend is plain HTTP, unless you add encryption for that hop.

In `Passthrough` mode, the proxy does not decrypt anything. It reads only the server name from the handshake and forwards the encrypted stream to the backend. The backend holds the certificate. Passthrough uses the protocol `TLS` and a TLSRoute instead of an HTTPRoute, because the proxy cannot read HTTP inside the stream.

Encryption towards the backend and Passthrough each get their own detailed treatment later in this section. This module stays with `Terminate`.

## The certificate Secret

A listener in `Terminate` mode needs a Secret with a certificate and a key. The Secret must have the type `kubernetes.io/tls` and two keys:

- `tls.crt` holds the certificate chain in PEM (Privacy-Enhanced Mail) format.
- `tls.key` holds the private key in PEM format.

The certificate must list the host name in its SAN (Subject Alternative Name) field. A client that checks the name rejects a certificate whose SAN list does not hold the host.

The playground already has the Secret `bridge-tls`. If you had the files `tls.crt` and `tls.key`, you would create the Secret like this:

```sh
kubectl -n starfleet create secret tls bridge-tls --cert=tls.crt --key=tls.key
```

By default, the Secret must be in the same namespace as the Gateway. A Gateway may use a Secret in another namespace only when a ReferenceGrant in the namespace of the Secret allows it. A ReferenceGrant is a Gateway API object that permits references into its own namespace.

## The route

The listener now has a certificate, but it has nowhere to send requests. An HTTPRoute fills that gap. It attaches to the Gateway through `parentRefs` and names the backend Service.

Save this as `httproute-bridge.yaml`:

```yaml
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
  name: bridge
  namespace: starfleet
spec:
  parentRefs:
  - name: bridge
  hostnames:
  - bridge.example.test
  rules:
  - backendRefs:
    - name: probe
      port: 9898
```

Apply it:

```sh
kubectl apply -f httproute-bridge.yaml
```

Then check how many routes the listener holds:

```sh
kubectl -n starfleet get gateway bridge -o jsonpath='{.status.listeners[0].attachedRoutes}{"\n"}'
```

The command prints `1` when the route has attached.

A route attaches only when three things are true. The parent reference names the Gateway. The namespace of the route is allowed by `allowedRoutes`. The host names of the route overlap with the host name of the listener. A route that does not attach is not served, and its status says why.

## What happens to a request

You now have all the pieces. The drawing below shows how they work together for one request.

![Diagram: TLS termination on the bridge Gateway](images/tls-termination-flow.svg)

The `shuttle` pod sends HTTPS to the proxy Service, the `https` listener ends TLS with the certificate from `bridge-tls`, and the route sends plain HTTP to the `probe` Service.

Step by step, the request goes like this:

1. The client opens a TCP connection to the proxy Service on port 443. It sends a TLS ClientHello message that holds the server name.
2. Envoy picks the listener whose host name matches that name. It answers with the certificate from the Secret.
3. After the handshake, Envoy decrypts the request and finds the matching HTTPRoute rule.
4. Envoy sends the request as plain HTTP to a pod of the Service `probe` on port 9898.
5. The response travels back the same way. Envoy encrypts it before it leaves the proxy.

A Gateway turns a listener description into a running proxy. An HTTPS listener in `Terminate` mode presents the certificate from a Secret of type `kubernetes.io/tls`. Routes attach through `parentRefs`, and `allowedRoutes` and host names limit which routes may attach. The next step is to prove with a real request that this setup works.

## Common pitfalls

> [!WARNING]
> - **Using `protocol: HTTP` on a listener with TLS settings.** The listener must use `HTTPS` to terminate TLS.
> - **Storing the certificate in an `Opaque` Secret with other key names.** The listener needs type `kubernetes.io/tls` with `tls.crt` and `tls.key`.
> - **Using a certificate without the host name in its SAN list.** Clients that check the name reject it.
> - **Pointing at a Secret in another namespace without a ReferenceGrant.** The listener refuses the reference.
> - **Expecting the backend hop to be encrypted.** `Terminate` leaves the hop from the proxy to the pod as plain HTTP.
