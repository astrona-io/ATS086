# Cross-Namespace References, Renewal And Troubleshooting

A platform team often keeps certificates in a separate namespace, so that application teams cannot read the private keys. The Gateway then has to use a Secret from another namespace, and the Gateway API requires an explicit grant for that. In this part you learn the grant, how cert-manager renews a certificate, and how to find a fault in the chain of objects.

## Why a grant is needed

A reference from one namespace to an object in another namespace can let a user use something they do not own. If any Gateway could name any Secret, a user who can create Gateways could present the certificate of another team. The Gateway API blocks this. A reference across namespaces works only when the owner of the target namespace creates a **ReferenceGrant** in that namespace.

The grant lists who may refer and what they may refer to. The example below uses the namespace `vault` for the certificates. Create it first:

```sh
kubectl create namespace vault
```

## The Certificate in its own namespace

The Gateway annotation creates the Certificate in the namespace of the Gateway. That does not fit this layout. So you write the Certificate by hand in `vault`, and you leave the annotation off the Gateway.

Save this as `certificate-bridge.yaml`:

```yaml
apiVersion: cert-manager.io/v1
kind: Certificate
metadata:
  name: bridge-cert
  namespace: vault
spec:
  secretName: bridge-tls
  dnsNames:
  - bridge.example.test
  issuerRef:
    name: starfleet-ca
    kind: ClusterIssuer
    group: cert-manager.io
```

Apply it:

```sh
kubectl apply -f certificate-bridge.yaml
```

cert-manager issues the certificate into the Secret `bridge-tls` in `vault`. The ClusterIssuer works here because it serves every namespace.

## The reference and the grant

The Gateway now names the namespace of the Secret in its certificate reference.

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
        namespace: vault
```

Apply it and read the listener conditions:

```sh
kubectl apply -f gateway-bridge.yaml
kubectl -n starfleet get gateway bridge -o jsonpath='{range .status.listeners[0].conditions[*]}{.type}={.status} {.reason}{"\n"}{end}'
```

Without a grant, the listener shows `ResolvedRefs=False` with the reason `RefNotPermitted`. The grant fixes this. It sits in `vault` and lets Gateways in `starfleet` refer to Secrets in `vault`.

Save this as `referencegrant-starfleet-gateways.yaml`:

```yaml
apiVersion: gateway.networking.k8s.io/v1beta1
kind: ReferenceGrant
metadata:
  name: allow-starfleet-gateways
  namespace: vault
spec:
  from:
  - group: gateway.networking.k8s.io
    kind: Gateway
    namespace: starfleet
  to:
  - group: ""
    kind: Secret
```

Apply it:

```sh
kubectl apply -f referencegrant-starfleet-gateways.yaml
```

Read the listener conditions again. `ResolvedRefs` turns `True`. You do not restart anything, because the controller watches grants and checks the Gateway again.

![Diagram: A ReferenceGrant lets the Gateway use a Secret in another namespace](images/referencegrant-secret.svg)

The drawing shows the Gateway in `starfleet`, the Secret and the grant in `vault`, and the grant that lets the reference through.

An optional `name` in an entry under `to` narrows the grant to one Secret. The example uses the API version `v1beta1`, which every current release serves. Gateway API v1.6 serves the same object as `v1` too.

## Renewal

With the Secret in place, cert-manager keeps it valid. A Certificate has a lifetime and a renewal point:

- `duration` sets the lifetime. If you leave it out, the default is 90 days.
- `renewBefore` sets how long before the expiry date cert-manager starts to renew. If you leave it out, cert-manager renews when one third of the lifetime is left.

At the renewal point, cert-manager creates a new CertificateRequest. It writes the new certificate into the same Secret and keeps the Secret name. Envoy Gateway watches the Secret and loads the new certificate into the proxy without a restart. A short lifetime limits the damage of a leaked key, and automatic renewal makes a short lifetime practical.

Print the dates of the certificate:

```sh
kubectl -n vault get certificate bridge-cert -o jsonpath='{.status.notBefore}{"\n"}{.status.notAfter}{"\n"}{.status.renewalTime}{"\n"}'
```

The three lines show when the certificate became valid, when it expires and when cert-manager plans to renew it.

## Troubleshooting the chain

When a listener has no working certificate, walk the chain from the top down. Stop at the first object that is not healthy:

1. **The Gateway.** `kubectl describe gateway` shows the listener conditions. `InvalidCertificateRef` means that the Secret does not exist yet or is broken. `RefNotPermitted` means that a grant is missing.
2. **The Certificate.** `kubectl describe certificate` shows the condition `Ready` and the events. A message that it waits for a CertificateRequest points one step down.
3. **The CertificateRequest.** `kubectl get certificaterequest` shows the columns `APPROVED` and `READY`. A request that is not ready names the issuer error in its message.
4. **The issuer.** `kubectl describe clusterissuer starfleet-ca` shows whether the issuer is ready. A CA issuer that cannot find its Secret is not ready.
5. **For ACME, the Order and the Challenge.** They show whether the server could check the name.

A few messages come up often:

- **The issuer is not found.** The name or the kind in `issuerRef` is wrong, or an Issuer sits in another namespace.
- **The Secret exists but holds no certificate yet.** The listener condition clears when the Certificate becomes ready. Wait, and describe the Certificate.
- **The Certificate is ready, but the client rejects it.** The client does not trust the CA, or the name in the request is not in the certificate.

A reference to a Secret in another namespace needs a ReferenceGrant in the namespace of the Secret. Renewal writes a new certificate into the same Secret, and the Gateway loads it without a restart. When something fails, read the condition and the events of each object in order: Gateway, Certificate, CertificateRequest, issuer. Before you call a setup finished, check that the Certificate is ready, the listener shows `ResolvedRefs=True`, the client trusts the issuer, and the renewal time lies well before the expiry date.

## Common pitfalls

> [!WARNING]
> - **Creating the ReferenceGrant in the namespace of the Gateway.** It must be in the namespace of the Secret.
> - **Listing the wrong namespace in `from`.** The grant must name the namespace of the Gateway.
> - **Using the annotation and expecting the Certificate in another namespace.** The annotation always creates it next to the Gateway.
> - **Setting `renewBefore` longer than `duration`.** cert-manager cannot keep such a certificate stable.
> - **Checking only the Gateway.** Open the Certificate and the CertificateRequest too.
