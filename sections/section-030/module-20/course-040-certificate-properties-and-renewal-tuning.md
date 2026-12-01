# Certificate Properties And Renewal Tuning

The defaults of cert-manager suit most sites. Still, an operator must know which fields exist and what each one does. In this part you learn the lifetime and the renewal time of a certificate, the key type and key rotation, and the Gateway annotations that set the same values.

## The Certificate fields

A Certificate says what cert-manager must keep valid. These are its main fields:

- `secretName` is the Secret that stores the certificate and the key.
- `dnsNames` lists the names in the certificate.
- `issuerRef` names the issuer.
- `duration` is the lifetime you ask for. The default is 90 days.
- `renewBefore` is how long before the expiry date cert-manager starts to renew. By default, it renews when one third of the lifetime is left.
- `privateKey` sets the `algorithm` (`RSA`, `ECDSA` or `Ed25519`), the `size` and the `rotationPolicy`.

This Certificate sets all of them. It uses the ClusterIssuer `starfleet-ca` from the playground.

Save this as `certificate-bridge.yaml`:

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
    name: starfleet-ca
    kind: ClusterIssuer
    group: cert-manager.io
```

The duration `2160h` is 90 days, and `360h` is 15 days. So cert-manager renews when 15 days are left.

Apply it:

```sh
kubectl apply -f certificate-bridge.yaml
```

Then check what cert-manager decided:

```sh
kubectl -n starfleet get certificate bridge -o jsonpath='{.status.notAfter}{" "}{.status.renewalTime}{"\n"}'
```

The first value is the expiry date, `notAfter`. The second value is `renewalTime`, the time when cert-manager plans to renew. If the issuer does not exist, the Certificate stays not ready, and `kubectl -n starfleet describe certificate bridge` shows why.

If a Certificate created by the Gateway annotation already writes to `bridge-tls`, delete that Gateway first. Two Certificates must never write to the same Secret.

## Key rotation

The `rotationPolicy` decides what happens to the private key at renewal. With `Always`, cert-manager creates a new key at every renewal. Since cert-manager v1.18, `Always` is the default. With `Never`, cert-manager keeps the same key and only gets a new certificate for it.

A new key at each renewal limits the damage of a stolen key. A system that pins the key, which means it accepts only one known key, breaks after each renewal. For such a system, set `Never` and plan key changes by hand.

## Limits of the issuer

You can ask for any lifetime, but the issuer decides what it signs. A private CA issuer signs the lifetime you ask for. A public ACME issuer such as Let's Encrypt sets the lifetime itself and ignores your request. Keep `renewBefore` well below `duration`. If `renewBefore` is close to the lifetime, cert-manager renews over and over again.

## Setting the values from the Gateway

When cert-manager creates the Certificate from a Gateway annotation, you set the same fields with more annotations on the Gateway:

- `cert-manager.io/duration` sets `duration`.
- `cert-manager.io/renew-before` sets `renewBefore`.
- `cert-manager.io/private-key-algorithm` sets the key type.
- `cert-manager.io/private-key-size` sets the key size.
- `cert-manager.io/private-key-rotation-policy` sets `rotationPolicy`.
- `cert-manager.io/revision-history-limit` sets how many old CertificateRequests cert-manager keeps. Since cert-manager v1.18, the default is one.

The annotations keep the settings next to the listener that uses the certificate.

## Forcing a renewal

To test a renewal without waiting, ask cert-manager to issue the certificate again. The command needs the `cmctl` tool, which you install separately.

```sh
cmctl renew bridge -n starfleet
```

The Secret then holds a new certificate. Envoy Gateway reads the new Secret and serves it without a restart of the proxy. Print `notBefore` from the Certificate status to see the new start date.

The lifetime and the renewal time control when a certificate is replaced. The key algorithm, the size and the rotation policy control the private key. Gateway annotations set the same fields when cert-manager creates the Certificate for you. Always read `notAfter` and `renewalTime` to confirm what cert-manager will do.

## Common pitfalls

> [!WARNING]
> - **Setting `renewBefore` close to `duration`.** The certificate renews almost all the time.
> - **Keeping the default `rotationPolicy: Always` for a client that pins the key.** That client fails after the next renewal.
> - **Expecting a public issuer to honour a custom `duration`.** It sets the lifetime itself.
> - **Pointing two Certificates at the same Secret.** They overwrite each other's certificate.
