---
draft: true
exam_objectives:
- Managing TLS Certificates for Gateway API
---
# Certificate Properties And Renewal Tuning

The defaults of cert-manager are good for most sites, but an operator must know which fields exist and what each one does. This part covers the lifetime of a certificate, the renewal time, the key type and key rotation, and the annotations that set them from a Gateway.

## The Certificate fields

A Certificate object says what cert-manager must keep valid. Its main fields are these.

- `secretName` is the Secret where the certificate and key are stored.
- `dnsNames` lists the names in the certificate.
- `issuerRef` names the issuer.
- `duration` is the requested lifetime. The default is 90 days.
- `renewBefore` is how long before expiry cert-manager starts to renew. The default is one third of the duration.
- `privateKey` sets the `algorithm` (`RSA`, `ECDSA` or `Ed25519`), the `size` and the `rotationPolicy`.

Save this Certificate as `certificate-bridge.yaml`. It assumes an issuer named `bridge-ca` in the namespace.

```yaml
apiVersion: cert-manager.io/v1
kind: Certificate
metadata:
  name: bridge
  namespace: starfleet
spec:
  secretName: bridge-tls
  dnsNames:
  - bridge.example.test
  duration: 2160h
  renewBefore: 360h
  privateKey:
    algorithm: ECDSA
    size: 256
    rotationPolicy: Always
  issuerRef:
    name: bridge-ca
    kind: Issuer
```

The duration `2160h` is 90 days and `360h` is 15 days, so cert-manager renews when 15 days remain.

<!-- astrona:playground:renew -->

Apply it and check what cert-manager decided.

```sh
kubectl apply -f certificate-bridge.yaml
kubectl -n starfleet get certificate bridge -o jsonpath='{.status.notAfter}{" "}{.status.renewalTime}{"\n"}'
```

The two fields `notAfter` and `renewalTime` show the expiry and the time at which cert-manager plans to renew. If the issuer does not exist, the Certificate stays not ready, and `kubectl describe certificate bridge` shows why.

## Key rotation

The `rotationPolicy` decides what happens to the private key at renewal. With `Never`, the default, cert-manager reuses the same key and gets a new certificate for it. With `Always`, it generates a new key at every renewal. `Always` limits the damage of a stolen key, but any system that pins the key must be updated.

## Limits of the issuer

A short `duration` is allowed only if the issuer accepts it. A private CA issuer accepts the value. Let's Encrypt issues 90-day certificates and ignores a different request. A very short `duration` with a `renewBefore` larger than it makes cert-manager renew in a loop, so keep `renewBefore` well below `duration`.

## Setting the values from the Gateway

When cert-manager creates the Certificate from a Gateway annotation, the same fields can be set with annotations on the Gateway: `cert-manager.io/duration`, `cert-manager.io/renew-before`, `cert-manager.io/private-key-algorithm`, `cert-manager.io/private-key-size` and `cert-manager.io/private-key-rotation-policy`. This keeps the settings next to the listener that uses the certificate.

## Forcing a renewal

To test a renewal without waiting, ask cert-manager to issue again. The command needs the `cmctl` tool, which is installed separately.

```sh
cmctl renew bridge -n starfleet
```

The Secret then holds a new certificate. Envoy Gateway reads the new Secret and serves it without restarting the proxy.

## What you know now

Duration and renewal time control the lifetime. The key algorithm, size and rotation policy control the private key. The Gateway annotations set the same fields. Always check `notAfter` and `renewalTime` to confirm what cert-manager will do.

## Common pitfalls

> [!WARNING]
> - **Setting `renewBefore` close to `duration`.** The certificate renews almost constantly.
> - **Using `rotationPolicy: Always` with a pinned key.** The clients that pin the old key fail after the next renewal.
> - **Expecting a short `duration` from a public issuer.** It ignores the request.
