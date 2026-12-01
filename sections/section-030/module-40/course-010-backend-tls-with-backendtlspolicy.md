# Backend TLS With BackendTLSPolicy

The HTTPS listener of the Gateway `bridge` ends TLS (Transport Layer Security). The Envoy proxy decrypts the request and sends it on to `probe` port 9898 in plain text. Anyone who can read traffic inside the cluster can read that hop. On this page, you make the proxy open a new TLS connection to the backend and check the certificate the backend sends. This setup is often called re-encryption, because the traffic is encrypted again after the Gateway.

## Three places where TLS can end

A Gateway can handle TLS in three ways:

- **Terminate.** The Gateway ends TLS and sends plain HTTP to the backend. The client sees the certificate of the Gateway.
- **Re-encrypt.** The Gateway ends TLS, reads the request, and opens a new TLS connection to the backend. The client sees the certificate of the Gateway, and the Gateway checks the certificate of the backend.
- **Passthrough.** The Gateway does not decrypt anything. It reads only the SNI (Server Name Indication) name and sends the encrypted bytes to the backend. The client sees the certificate of the backend.

Re-encryption is the only one of the three in which the Gateway can both read the HTTP request and protect the hop to the backend. The Gateway API configures it with a BackendTLSPolicy.

![Diagram: terminate, re-encrypt and passthrough, with the hop that carries plain text marked](images/tls-termination-modes.svg)

The diagram shows where the traffic is encrypted in each mode and which certificate the client sees.

## What a BackendTLSPolicy says

A BackendTLSPolicy (`gateway.networking.k8s.io/v1`) attaches to a Service. It tells the Gateway three things:

- **Which port uses TLS.** `targetRefs` names the Service. Its `sectionName` names one Service port by the port name. Without `sectionName`, the policy applies to every port of the Service.
- **Which CA to trust.** A CA (certificate authority) is the party that signs certificates. `validation.caCertificateRefs` points at a ConfigMap whose key `ca.crt` holds the CA certificate in PEM format. PEM (Privacy-Enhanced Mail) is the text format that starts with `-----BEGIN CERTIFICATE-----`.
- **Which name to expect.** `validation.hostname` is the SNI name that the proxy sends to the backend. It is also the name that must appear in the backend certificate.

The policy needs either `caCertificateRefs` or `wellKnownCACertificates: System`, but not both. `System` makes the proxy trust the CA certificates of its operating system. That suits public backends outside the cluster, and support for it depends on the implementation.

![Diagram: the BackendTLSPolicy probe-tls targets port https of Service probe and trusts the CA in ConfigMap probe-ca](images/backend-tls-policy.svg)

The diagram shows the objects that the policy connects and the check that the proxy runs on the backend certificate.

## Store the backend CA in a ConfigMap

The Service `probe` has two ports. Port `http` (9898) serves plain HTTP. Port `https` (9899) serves HTTPS with the certificate from the Secret `probe-tls`. That certificate is valid for `probe.internal.test`, and the playground CA signed it. The Secret also holds the CA certificate in its key `ca.crt`.

A BackendTLSPolicy reads the CA from a ConfigMap, not from a Secret. A CA certificate is public, so a ConfigMap is the right place for it. Copy the CA certificate out of the Secret and into a ConfigMap named `probe-ca`:

```sh
kubectl -n starfleet get secret probe-tls -o jsonpath='{.data.ca\.crt}' | base64 -d > probe-ca.crt
kubectl -n starfleet create configmap probe-ca --from-file=ca.crt=probe-ca.crt
```

The option `--from-file=ca.crt=probe-ca.crt` stores the file under the key `ca.crt`, which is the key the policy reads.

## Send the route to the TLS port

The route `bridge` still sends requests to port 9898. Move it to port 9899. Save this as `httproute-bridge.yaml`:

```yaml
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
  name: bridge
  namespace: starfleet
spec:
  parentRefs:
  - name: bridge
    sectionName: https
  hostnames:
  - bridge.example.test
  rules:
  - backendRefs:
    - name: probe
      port: 9899
```

Apply it:

```sh
kubectl apply -f httproute-bridge.yaml
```

Then send a request through the Gateway. The option `--cacert` makes `curl` trust the playground CA, so `curl` can check the certificate of the Gateway:

```sh
ADDRESS="$(kubectl -n envoy-gateway-system get svc -l gateway.envoyproxy.io/owning-gateway-name=bridge,gateway.envoyproxy.io/owning-gateway-namespace=starfleet -o jsonpath='{.items[0].spec.clusterIP}')"
kubectl -n starfleet exec shuttle -- curl -s -m 8 --cacert /etc/shuttle/ca.crt --resolve bridge.example.test:443:"$ADDRESS" -o /dev/null -w '%{http_code}\n' https://bridge.example.test/healthz
```

The request no longer returns `200`. The proxy still sends plain HTTP, but port 9899 expects a TLS handshake. The proxy does not know that this port uses TLS until a policy tells it.

## Create the BackendTLSPolicy

Save this as `backendtlspolicy-probe-tls.yaml`:

```yaml
apiVersion: gateway.networking.k8s.io/v1
kind: BackendTLSPolicy
metadata:
  name: probe-tls
  namespace: starfleet
spec:
  targetRefs:
  - group: ""
    kind: Service
    name: probe
    sectionName: https
  validation:
    caCertificateRefs:
    - group: ""
      kind: ConfigMap
      name: probe-ca
    hostname: probe.internal.test
```

Apply it:

```sh
kubectl apply -f backendtlspolicy-probe-tls.yaml
```

Then check the result. The status of a BackendTLSPolicy lists each Gateway that uses it as an ancestor, with an `Accepted` and a `ResolvedRefs` condition:

```sh
kubectl -n starfleet get backendtlspolicy probe-tls -o jsonpath='{range .status.ancestors[*].conditions[*]}{.type}{"="}{.status}{" "}{end}{"\n"}'
```

Both conditions must be `True`. `ResolvedRefs` turns `False` with the reason `InvalidCACertificateRef` when the ConfigMap is missing or has no key `ca.crt`.

Send the same request again:

```sh
kubectl -n starfleet exec shuttle -- curl -s -m 8 --cacert /etc/shuttle/ca.crt --resolve bridge.example.test:443:"$ADDRESS" -o /dev/null -w '%{http_code}\n' https://bridge.example.test/healthz
```

The command prints `200`. The client talks TLS to the Gateway, and the Gateway talks TLS to `probe`. The proxy sent the SNI name `probe.internal.test`, received the backend certificate and checked two things: the playground CA signed it, and `probe.internal.test` is one of its names.

## When the check fails

Change `validation.hostname` to a name that is not in the backend certificate, such as `wrong.internal.test`, and apply the policy again. The request now fails, because the backend certificate does not match the expected name. The proxy cannot reach the backend, so it answers with an error status instead of `200`. Set the name back to `probe.internal.test` when you are done.

The field `validation.subjectAltNames` gives a list of names or URIs to check instead of `hostname`. Use it when the backend certificate does not contain the SNI name, for example when the certificate names a workload identity. When you set `subjectAltNames`, the proxy still sends `hostname` as SNI, but it checks the certificate only against the list.

## The Gateway as a client

Some backends ask the client for a certificate too. Then the Gateway itself must present a client certificate when it connects. The Gateway field `spec.tls.backend.clientCertificateRef` names a Secret with that certificate and key. The Gateway sends it on every TLS connection to a backend.

You now have TLS on both hops, and the Gateway checks the backend before it sends any request. In this setup, the Gateway still decrypts the traffic in the middle. The open question is how to keep the Gateway out of the encryption entirely.

## Common pitfalls

> [!WARNING]
> - **Storing the CA in a Secret.** `caCertificateRefs` reads a ConfigMap with the key `ca.crt`. A wrong kind or key makes `ResolvedRefs` `False`.
> - **Leaving out `sectionName`.** The policy then applies to every port of the Service, so the proxy also tries TLS on the plain HTTP port.
> - **A `hostname` that is not in the backend certificate.** The check fails and every request through the route fails.
> - **Pointing the route at the TLS port without a policy.** The proxy sends plain HTTP to a port that expects TLS.
> - **Setting both `caCertificateRefs` and `wellKnownCACertificates`.** The API server rejects the policy, because exactly one of them is allowed.
