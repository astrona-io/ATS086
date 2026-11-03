---
draft: true
exam_objectives:
- Managing TLS Certificates for Gateway API
---
# ACME And Let's Encrypt With Gateway API

A self-signed or private issuer is enough for a lab, but a public site needs a certificate that browsers trust. The usual way to get one is the Automated Certificate Management Environment (ACME) protocol, used by Let's Encrypt. This part explains how cert-manager proves control of a domain when the proof must go through a Gateway.

## What ACME does

An ACME server issues a certificate only after the client proves that it controls the domain. The proof is a challenge. cert-manager creates an Order for the certificate and one Challenge per domain name, and it solves the challenge in one of two ways.

With HTTP-01, the ACME server requests a token from a well-known path under `/.well-known/acme-challenge/` on port 80 of the domain. cert-manager must serve that token. With DNS-01, cert-manager creates a TXT record in the DNS zone of the domain. DNS-01 is the only way to get a wildcard certificate, and it needs credentials for the DNS provider.

## HTTP-01 through a Gateway

For Gateway API, cert-manager does not create an Ingress. It creates a temporary HTTPRoute that serves the token, and it attaches that route to a Gateway that you name. The Gateway must have an HTTP listener on port 80 that allows the route.

Save this issuer as `clusterissuer-acme-staging.yaml`. It uses the staging server of Let's Encrypt, which issues certificates that browsers do not trust but has generous limits.

```yaml
apiVersion: cert-manager.io/v1
kind: ClusterIssuer
metadata:
  name: letsencrypt-staging
spec:
  acme:
    server: https://acme-staging-v02.api.letsencrypt.org/directory
    email: admin@example.com
    privateKeySecretRef:
      name: letsencrypt-staging-account
    solvers:
    - http01:
        gatewayHTTPRoute:
          parentRefs:
          - name: bridge
            namespace: starfleet
            kind: Gateway
```

The `privateKeySecretRef` names the Secret where cert-manager stores the ACME account key. The `parentRefs` entry names the Gateway on which the temporary route is attached.

<!-- astrona:playground:renew -->

Apply it and read its status.

```sh
kubectl apply -f clusterissuer-acme-staging.yaml
kubectl get clusterissuer letsencrypt-staging -o jsonpath='{.status.conditions[0].type}={.status.conditions[0].status}{"\n"}'
```

In a sandbox without a public domain the registration needs outbound internet access, and a challenge cannot complete because the ACME server cannot reach your cluster. The issuer can show `Ready=True` after registration, but a Certificate that uses it stays pending.

## The chain of objects

A Certificate leads to a CertificateRequest, then to an Order, then to a Challenge. When a certificate is pending, read these in this order: `kubectl get certificate,certificaterequest,order,challenge -A`. The `status.reason` of the Challenge usually names the problem, such as a path that does not return the token or a name that does not resolve.

## What a public ACME setup needs

The domain name must resolve to the public address of the Gateway. Port 80 must be reachable from the internet for HTTP-01. The HTTP listener must allow the cert-manager route and must not redirect the challenge path to HTTPS before the token is served in a way the ACME server rejects. Use the staging server while you test, and switch to the production server `https://acme-v02.api.letsencrypt.org/directory` only when the flow works, because the production server limits failed validations.

## What you know now

ACME proves domain control with a challenge. For Gateway API, HTTP-01 uses a temporary HTTPRoute attached to a named Gateway, and DNS-01 uses a TXT record and is the only way to get a wildcard certificate. The Certificate, Order and Challenge objects show where an issuance stops.

## Common pitfalls

> [!WARNING]
> - **Testing against the production server.** Repeated failures reach its rate limits.
> - **Having no HTTP listener on port 80.** The solver route has nowhere to attach.
> - **Expecting HTTP-01 to give a wildcard certificate.** Only DNS-01 can.
