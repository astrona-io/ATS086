# ACME And Let's Encrypt With Gateway API

A private issuer is enough for a lab, but a public site needs a certificate that browsers trust. The usual way to get one is the ACME (Automatic Certificate Management Environment) protocol. Let's Encrypt is a public certificate authority that uses it. In this part you learn how cert-manager proves that you control a domain when the proof has to go through a Gateway.

## What ACME does

An ACME server issues a certificate only after the client proves that it controls the domain. This proof is called a challenge. cert-manager creates an Order for the certificate and one Challenge for each domain name. It then solves each challenge in one of two ways:

- **HTTP-01.** The ACME server asks for a token on port 80 of the domain, under the path `/.well-known/acme-challenge/`. cert-manager must serve that token.
- **DNS-01.** cert-manager creates a TXT record in the DNS zone of the domain. This method needs credentials for the DNS provider. It is the only way to get a wildcard certificate.

## HTTP-01 through a Gateway

With the Gateway API, cert-manager does not create an Ingress to serve the token. It creates a short-lived HTTPRoute instead, and attaches it to a Gateway that you name. That Gateway needs an HTTP listener on port 80 that allows the route.

This issuer uses the staging server of Let's Encrypt. The staging server issues certificates that browsers do not trust, but it has much higher limits. That makes it the right place to test.

Save this as `clusterissuer-acme-staging.yaml`:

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

The fields have these jobs:

- `server` is the address of the ACME directory.
- `privateKeySecretRef` names the Secret where cert-manager stores the key of the ACME account.
- `gatewayHTTPRoute.parentRefs` names the Gateway that the short-lived route attaches to.

Apply it:

```sh
kubectl apply -f clusterissuer-acme-staging.yaml
```

Then read its status:

```sh
kubectl get clusterissuer letsencrypt-staging -o jsonpath='{.status.conditions[0].type}={.status.conditions[0].status}{"\n"}'
```

To register the account, the cluster needs outbound internet access. The playground has no public domain, so the ACME server cannot reach your cluster to check a challenge. The issuer can show `Ready=True` after it registers, but a Certificate that uses it stays pending.

## The chain of objects

An ACME issuance has more steps than a CA issuance. A Certificate leads to a CertificateRequest, then to an Order, then to a Challenge. When a certificate stays pending, read all four at once:

```sh
kubectl get certificate,certificaterequest,order,challenge -A
```

The `status.reason` of the Challenge usually names the problem. Typical examples are a path that does not return the token, or a name that does not resolve.

## What a public setup needs

A working public setup needs a few things outside cert-manager:

- The domain name must resolve to the public address of the Gateway.
- For HTTP-01, port 80 must be reachable from the internet.
- The HTTP listener must allow the cert-manager route.
- A rule that redirects all HTTP requests to HTTPS can catch the challenge request. Check that a request for the challenge path on port 80 reaches the token.

Test with the staging server first. Switch to the production server, `https://acme-v02.api.letsencrypt.org/directory`, only when the whole flow works. The production server limits failed validations, and too many failures block you for a while.

ACME proves control of a domain with a challenge. With the Gateway API, HTTP-01 uses a short-lived HTTPRoute on a Gateway that you name, and DNS-01 uses a TXT record and is the only way to get a wildcard certificate. The Certificate, CertificateRequest, Order and Challenge show where an issuance stops. Whichever issuer you use, the Certificate fields decide the lifetime and the key of the result.

## Common pitfalls

> [!WARNING]
> - **Testing against the production server.** Repeated failures hit its limits.
> - **Having no HTTP listener on port 80.** The solver route has nowhere to attach.
> - **Expecting HTTP-01 to give a wildcard certificate.** Only DNS-01 can.
> - **Redirecting the challenge path away before the token is served.** The ACME server never sees the token.
