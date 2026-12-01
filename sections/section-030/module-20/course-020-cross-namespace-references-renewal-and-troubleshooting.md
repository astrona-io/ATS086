---
draft: true
exam_objectives:
- Managing TLS Certificates for Gateway API
---
# Cross-Namespace References, Renewal And Troubleshooting

A platform team often keeps certificates in a separate namespace, so that application teams cannot read the private keys. The Gateway then has to reference a Secret in another namespace, and the Gateway API requires an explicit grant for that. This part explains the grant, the renewal of certificates and the way to find a fault in the chain.

## Why a grant is needed

A reference from one namespace to an object in another namespace could let a user read or use something that they do not own. If any Gateway could name any Secret, a user who can create Gateways could present another team's certificate. The Gateway API avoids this: a cross-namespace reference works only when the owner of the target namespace creates a **ReferenceGrant** in it.

The grant lists who may refer and what they may refer to:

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

This grant sits in the namespace `vault`. It permits Gateways in the namespace `starfleet` to refer to Secrets in `vault`. An optional `name` in an entry of `to` narrows it to one Secret.

## The reference

The Gateway names the namespace in the certificate reference:

```yaml
    tls:
      mode: Terminate
      certificateRefs:
      - kind: Secret
        name: bridge-tls
        namespace: vault
```

Without the grant, the listener condition `ResolvedRefs` is false with the reason `RefNotPermitted`. The grant takes effect without restarting anything: the controller watches the grants and reevaluates the Gateway.

The annotation shortcut does not fit this layout, because it creates the Certificate in the namespace of the Gateway. For the cross-namespace layout, write the Certificate by hand in the namespace `vault` with `secretName: bridge-tls`, and keep the Gateway free of the annotation.

## Renewal

A Certificate has a lifetime and a renewal point. The `duration` field sets the lifetime. If it is not set, the default is 90 days. The `renewBefore` field sets how long before the expiry date cert-manager starts the renewal. If it is not set, cert-manager renews when one third of the lifetime remains.

When the renewal point arrives, cert-manager creates a new CertificateRequest, writes the new certificate into the same Secret and keeps the Secret name. The Gateway controller watches the Secret and loads the new certificate into the proxy without a restart. A short lifetime limits the damage of a leaked key, and renewal makes it practical.

Print the dates of a certificate with:

```sh
kubectl -n vault get certificate bridge-cert -o jsonpath='{.status.notBefore}{"\n"}{.status.notAfter}{"\n"}{.status.renewalTime}{"\n"}'
```

## Troubleshooting the chain

Work from the top of the chain to the bottom and stop at the first object that is not healthy:

1. **The Gateway.** `kubectl describe gateway` shows the listener conditions. `InvalidCertificateRef` means that the Secret does not exist yet or is wrong. `RefNotPermitted` means that a grant is missing.
2. **The Certificate.** `kubectl describe certificate` shows the condition `Ready` and the events. A waiting Certificate with the message that it is waiting for the CertificateRequest points one step down.
3. **The CertificateRequest.** `kubectl get certificaterequest` shows `Approved` and `Ready`. A request that is not ready names the issuer error in its message.
4. **The issuer.** `kubectl describe clusterissuer starfleet-ca` shows whether the issuer is ready. A CA issuer that cannot find its Secret is not ready.
5. **For ACME: the Order and Challenge.** They show whether the server could check the name.

Common messages and causes:

- *The issuer is not found.* The name or the kind in `issuerRef` is wrong, or an Issuer is in another namespace.
- *The Secret exists but has no certificate yet.* The listener condition clears when the Certificate becomes ready. Wait and describe the Certificate.
- *The Certificate is ready but the client rejects it.* The client does not trust the CA, or the name in the request is not in the certificate.

## What you know now

A cross-namespace Secret reference needs a ReferenceGrant in the namespace of the Secret. Renewal replaces the certificate in the same Secret, starting at the renewal time, and the Gateway loads it without a restart. When something fails, go from the Gateway to the Certificate to the CertificateRequest to the issuer and read the condition and the events of each.

## A short checklist

Before you call a certificate setup finished, check these points:

- The Certificate is ready and the Secret holds a certificate and a key.
- The listener condition `ResolvedRefs` is true.
- The client trusts the issuer, or the test uses `-k` on purpose.
- The renewal time in the status lies well before the expiry date.

## Common pitfalls

- Creating the ReferenceGrant in the Gateway namespace. It must be in the namespace of the Secret.
- Listing the wrong namespace in `from`.
- Using the annotation shortcut and expecting the Certificate to appear in another namespace.
- Setting `renewBefore` longer than the `duration`.
- Diagnosing only the Gateway and never opening the Certificate.
