---
draft: true
exam_objectives:
- Managing TLS Certificates for Gateway API
---
# Issuers, Certificates And The Gateway Annotation

cert-manager adds a small set of custom resources to the cluster. This part explains each one, the chain of objects that cert-manager builds when a certificate is requested and the shortcut for Gateways: an annotation that makes cert-manager write the Certificate for you.

## Issuers

An issuer is the description of a certificate source. The resource comes in two scopes:

- An **Issuer** lives in a namespace and can be used only by Certificates in the same namespace.
- A **ClusterIssuer** has no namespace and can be used from every namespace. Its secret material must be in the namespace in which cert-manager looks for cluster-scoped data, which is `cert-manager` by default.

The type of the source is set in the `spec`:

- `selfSigned` signs a certificate with its own key. It is used to create a first CA, and in tests.
- `ca` signs with a CA certificate and key that are stored in a Secret. This is what the playground uses.
- `acme` talks to an ACME (Automatic Certificate Management Environment) server, such as a public certificate authority. The server checks that you control the name through a challenge before it signs.
- `vault` and `venafi` use external signing services.

The playground issuer is a ClusterIssuer of type `ca`:

```yaml
apiVersion: cert-manager.io/v1
kind: ClusterIssuer
metadata:
  name: starfleet-ca
spec:
  ca:
    secretName: starfleet-ca
```

Clients trust certificates from this issuer only if they have the CA certificate. A browser does not. For a public name, you would use an ACME issuer, whose root is already trusted by clients.

## The chain of objects

When a Certificate is created, cert-manager does this:

1. It reads the Certificate: host names, key settings, duration, issuer reference and the name of the target Secret.
2. It generates a private key and stores it temporarily.
3. It creates a **CertificateRequest** with a signing request that holds the public key and the names.
4. The issuer signs the request. For a CA issuer this is immediate. For ACME, cert-manager also creates an Order and one Challenge for each name, and the server signs after the challenges succeed.
5. cert-manager writes the signed certificate and the key into the Secret named in the Certificate and sets the condition `Ready` to true.

Each object has its own status and events, so a fault shows up at the step where it happened.

A hand-written Certificate looks like this:

```yaml
apiVersion: cert-manager.io/v1
kind: Certificate
metadata:
  name: bridge-cert
  namespace: starfleet
spec:
  secretName: bridge-tls
  dnsNames:
  - bridge.example.test
  issuerRef:
    name: starfleet-ca
    kind: ClusterIssuer
    group: cert-manager.io
```

## Gateway API support

cert-manager supports the Gateway API when the option `enableGatewayAPI` of its controller configuration is true. With Helm, you set it through the chart values:

```sh
helm upgrade --install cert-manager jetstack/cert-manager --namespace cert-manager --create-namespace \
  --set crds.enabled=true \
  --set config.apiVersion=controller.config.cert-manager.io/v1alpha1 \
  --set config.kind=ControllerConfiguration \
  --set config.enableGatewayAPI=true
```

The Gateway API CRDs must exist before the controller starts, or the controller must be restarted after they are installed. Without the option, the annotation described next is ignored and nothing is issued.

## The annotation

With the support on, you add one annotation to the Gateway and cert-manager creates the Certificates for it:

```yaml
apiVersion: gateway.networking.k8s.io/v1
kind: Gateway
metadata:
  name: bridge
  namespace: starfleet
  annotations:
    cert-manager.io/cluster-issuer: starfleet-ca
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
      - name: bridge-tls
```

The annotation `cert-manager.io/cluster-issuer` names a ClusterIssuer. The annotation `cert-manager.io/issuer` names an Issuer in the namespace of the Gateway. For each listener that fits the rules below, cert-manager creates a Certificate in the namespace of the Gateway. The Certificate uses the listener hostname as its DNS name and the name in `certificateRefs` as its Secret name.

The rules for a listener are:

- The listener must have a `hostname`, because the certificate needs a name.
- The listener must have `tls.mode: Terminate` and a `certificateRefs` entry. The first entry names the Secret.
- A wildcard hostname is allowed and produces a wildcard certificate.

Several listeners with the same Secret name and the same set of host names share one Certificate.

The Certificate that cert-manager creates has the Gateway as its owner. If you delete the Gateway, Kubernetes deletes the Certificate, and the Secret may remain.

## What you know now

An Issuer or ClusterIssuer describes where certificates come from. A Certificate leads cert-manager to create a CertificateRequest and, for ACME, an Order and Challenges, and the result goes into a Secret. With `enableGatewayAPI` on, the annotation `cert-manager.io/cluster-issuer` on a Gateway makes cert-manager create the Certificate for each HTTPS listener that has a hostname and a Secret name.

## Common pitfalls

- Naming a ClusterIssuer in the annotation `cert-manager.io/issuer`. The two annotations are separate.
- A listener without a hostname. cert-manager skips it and reports an event.
- Expecting clients to trust a private CA. Distribute the CA certificate to clients.
- Putting the CA Secret of a ClusterIssuer in an application namespace.
- Deleting the Gateway and expecting the Secret to vanish.
