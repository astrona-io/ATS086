# Client Certificates At The Gateway

In normal TLS (Transport Layer Security), only the server proves who it is. Any client that can reach the Gateway can open a connection. Some services must accept only known clients, such as other companies, devices or internal systems. In mutual TLS (mTLS), the client also sends a certificate, and the server checks it. On this page, you make the Gateway `bridge` ask every client for a certificate and reject clients without a valid one.

## How the Gateway checks a client

During the handshake, the Gateway sends a certificate request to the client. The client answers with its own certificate and proves that it holds the matching private key. The Gateway then checks that a CA (certificate authority) it trusts signed that certificate. A client without a certificate, or with a certificate from another CA, fails the check, and the Gateway ends the connection before any HTTP request reaches a backend.

The CA that signs client certificates is often not the CA that signs server certificates. The playground has two: `Starfleet Lab CA` signs the server certificates, and `Crew Lab CA` signs the client certificate of `shuttle`. The Gateway must trust `Crew Lab CA` for clients.

![Diagram: shuttle sends its client certificate, the Gateway checks it against the CA in ConfigMap client-ca, and a client without a certificate is rejected](images/client-certificate-check.svg)

The diagram shows the two clients and the check that decides which one gets through.

## Store the client CA in a ConfigMap

Like a BackendTLSPolicy, the Gateway reads the CA from a ConfigMap with the key `ca.crt`. Copy the client CA out of the Secret `crew-ca` and into a ConfigMap named `client-ca`:

```sh
kubectl -n starfleet get secret crew-ca -o jsonpath='{.data.ca\.crt}' | base64 -d > client-ca.crt
kubectl -n starfleet create configmap client-ca --from-file=ca.crt=client-ca.crt
```

## Turn on client validation

The Gateway field `spec.tls.frontend` sets client certificate validation. Frontend means the side of the Gateway that faces the clients. The block `default` applies to every HTTPS listener of the Gateway. Its `validation.caCertificateRefs` lists the ConfigMaps with the trusted CA certificates.

Save this as `gateway-bridge.yaml`:

```yaml
apiVersion: gateway.networking.k8s.io/v1
kind: Gateway
metadata:
  name: bridge
  namespace: starfleet
spec:
  gatewayClassName: eg
  tls:
    frontend:
      default:
        validation:
          caCertificateRefs:
          - group: ""
            kind: ConfigMap
            name: client-ca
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

Then check the result. The Gateway must stay `Programmed`:

```sh
kubectl -n starfleet get gateway bridge -o jsonpath='{.status.conditions[?(@.type=="Programmed")].status}{"\n"}'
```

The command prints `True`. If the ConfigMap is missing, the Gateway sets its `ResolvedRefs` condition to `False` and the message names the reference that failed.

## Test with and without a certificate

Store the address of the proxy Service, then send a request without a client certificate:

```sh
ADDRESS="$(kubectl -n envoy-gateway-system get svc -l gateway.envoyproxy.io/owning-gateway-name=bridge,gateway.envoyproxy.io/owning-gateway-namespace=starfleet -o jsonpath='{.items[0].spec.clusterIP}')"
kubectl -n starfleet exec shuttle -- curl -s -m 8 --cacert /etc/shuttle/ca.crt --resolve bridge.example.test:443:"$ADDRESS" -o /dev/null -w '%{http_code}\n' https://bridge.example.test/healthz
```

The request fails. The Gateway ends the TLS handshake, so no HTTP status comes back. `curl` prints `000` and exits with an error. Now send the client certificate and its key:

```sh
kubectl -n starfleet exec shuttle -- curl -s -m 8 --cacert /etc/shuttle/ca.crt --cert /etc/shuttle/tls.crt --key /etc/shuttle/tls.key --resolve bridge.example.test:443:"$ADDRESS" -o /dev/null -w '%{http_code}\n' https://bridge.example.test/healthz
```

The command prints `200`. `--cacert` lets `curl` check the Gateway, and `--cert` with `--key` lets the Gateway check `curl`. Both sides proved who they are.

## The two validation modes

The field `validation.mode` decides what happens to a client without a valid certificate:

- `AllowValidOnly` is the default. The Gateway accepts a connection only when the client sends a certificate that passes the check.
- `AllowInsecureFallback` accepts the connection even when the client sends no certificate or a certificate that fails the check. The Gateway leaves the decision to the backend.

`AllowInsecureFallback` is meant for testing or for a short move from no client certificates to required ones. When a Gateway uses it, Envoy Gateway sets the Gateway condition `InsecureFrontendValidationMode` to `True` as a warning.

## Different rules per port

The list `spec.tls.frontend.perPort` overrides the default for one port. Each entry has a `port` and a `tls.validation` block with its own `caCertificateRefs` and `mode`. Use it when, for example, port 443 serves the public and port 8443 serves partners with client certificates.

Client validation applies only to HTTPS listeners. A `TLS` listener in `Passthrough` mode never ends TLS, so the backend must check client certificates itself.

Envoy Gateway also has its own policy for this, the ClientTrafficPolicy (`gateway.envoyproxy.io/v1alpha1`) with `spec.tls.clientValidation.caCertificateRefs`. It works only with Envoy Gateway. The `spec.tls.frontend` field is part of the Gateway API, so it works with every implementation that supports it.

You now have a Gateway that admits only clients with a certificate from a trusted CA. Together with backend TLS and passthrough, you can now decide where TLS ends and who must prove who they are on every hop.

## Common pitfalls

> [!WARNING]
> - **Trusting the server CA for clients.** The client CA must be the CA that signed the client certificates. Here that is `Crew Lab CA`, not `Starfleet Lab CA`.
> - **Storing the CA in a Secret.** `caCertificateRefs` reads a ConfigMap with the key `ca.crt`.
> - **Leaving `AllowInsecureFallback` on.** Clients without certificates still get in, and only the warning condition shows it.
> - **Expecting client validation on a passthrough listener.** It applies only to HTTPS listeners.
> - **Sending `--cert` without `--key`.** `curl` needs the private key to prove that it holds the certificate.
