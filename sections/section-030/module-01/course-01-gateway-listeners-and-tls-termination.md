---
draft: true
exam_objectives:
- Managing TLS Certificates for Gateway API
---
# Gateway Listeners And TLS Termination

A Gateway is a description of an entry point. It does not carry traffic by itself. A controller reads the description and builds a data plane that listens on the requested ports. This part explains the objects, the fields that control TLS and the way a route finds its listener.

## The objects

The Gateway API splits the entry point into roles:

- A **GatewayClass** is a cluster-wide object that names a controller in the field `spec.controllerName`. For Envoy Gateway the value is `gateway.envoyproxy.io/gatewayclass-controller`.
- A **Gateway** belongs to a class through `spec.gatewayClassName`. It lists listeners.
- A **route** belongs to an application. It points at a Gateway with `parentRefs` and at Services with `backendRefs`.

The split lets the platform team own the Gateway and its certificates while application teams own the routes. The listener setting `allowedRoutes` controls which namespaces may attach routes. The default is the namespace of the Gateway only.

When you create a Gateway, Envoy Gateway starts an Envoy proxy deployment and a Service for it in the namespace `envoy-gateway-system`. The Service carries the labels `gateway.envoyproxy.io/owning-gateway-name` and `gateway.envoyproxy.io/owning-gateway-namespace`, so you can find it.

## An HTTPS listener

Save the Gateway to a file first, then apply it:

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

```sh
kubectl apply -f gateway.yaml
```

The fields have these jobs:

- `protocol: HTTPS` tells the controller to expect TLS and then HTTP inside it.
- `port` is the port of the listener.
- `hostname` limits the listener to one name. The controller compares it with the server name that the client sends in the handshake.
- `tls.mode: Terminate` makes the Gateway end the TLS session. This is the default mode.
- `tls.certificateRefs` lists the Secrets that hold the certificate and the key.

## Terminate and passthrough

The mode `Terminate` means that the proxy holds the private key. It decrypts the traffic, can read the HTTP request and can route by path, header or method. The traffic from the proxy to the backend is plain unless you configure encryption towards the backend.

The mode `Passthrough` means that the proxy does not decrypt. It reads only the server name from the handshake and forwards the encrypted stream to the backend. The backend then holds the certificate. Passthrough uses the protocol `TLS` and a `TLSRoute`, because the proxy cannot read HTTP in the stream. Choose passthrough when the backend must keep the private key, or when the client certificate has to reach the backend unchanged.

## The certificate Secret

The Secret that a listener references must be of type `kubernetes.io/tls` and must have two keys: `tls.crt` with the certificate chain in PEM (Privacy-Enhanced Mail) format and `tls.key` with the private key. The certificate must name the host in its subject alternative names (SAN). A client that checks the name will reject a certificate whose SAN list does not hold the host name.

Create a Secret from files with:

```sh
kubectl -n starfleet create secret tls bridge-tls --cert=tls.crt --key=tls.key
```

By default, the Secret must live in the same namespace as the Gateway. A reference to a Secret in another namespace is allowed only when a ReferenceGrant in the namespace of the Secret permits it.

## The route

An HTTPRoute attaches to the listener through `parentRefs`:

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

The route attaches when three conditions hold: the parent reference names the Gateway, the namespace of the route is allowed by `allowedRoutes`, and the route hostnames intersect with the listener hostname. A route that does not attach is not served, and its status explains why.

## What happens to a request

The numbers below follow one request:

1. The client opens a TCP connection to the proxy Service on port 443 and sends a TLS ClientHello with the server name.
2. Envoy picks the listener whose hostname matches the name and answers with the certificate from the Secret.
3. After the handshake, Envoy decrypts the request and finds the matching HTTPRoute rule.
4. Envoy sends the plain request to a pod of the Service `probe` on port 9898.
5. The response goes back through the same path and is encrypted on the way out.

## What you know now

A Gateway turns a listener description into a running proxy. An HTTPS listener with `tls.mode: Terminate` and `certificateRefs` makes the proxy present the certificate from a Secret of type `kubernetes.io/tls`. Routes attach with `parentRefs` and are limited by `allowedRoutes` and by hostnames. Passthrough is the alternative when the backend holds the key.

## Common pitfalls

- Using `protocol: HTTP` on a listener that has TLS settings.
- Putting the certificate and key in an Opaque Secret with other key names.
- Using a certificate that does not name the host in its SAN list.
- Referencing a Secret in another namespace without a ReferenceGrant.
- Expecting the backend traffic to be encrypted. Terminate leaves it plain.
