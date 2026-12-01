# Issuers, Certificates And The Gateway Annotation

cert-manager adds a small set of custom resources to the cluster. In this part you learn what each one does and which chain of objects cert-manager builds when you ask for a certificate. You also learn the shortcut for Gateways: an annotation that makes cert-manager write the Certificate for you.

## Issuers

An issuer describes where certificates come from. The resource comes in two scopes:

- An **Issuer** lives in a namespace. Only Certificates in the same namespace can use it.
- A **ClusterIssuer** has no namespace. Certificates in every namespace can use it. Its secret material must be in the namespace where cert-manager looks for cluster-wide data. By default, that namespace is `cert-manager`.

The `spec` of an issuer sets its type:

- `selfSigned` signs a certificate with the certificate's own key. You use it to create a first CA (certificate authority), and in tests.
- `ca` signs with a CA certificate and key stored in a Secret. The playground uses this type.
- `acme` talks to an ACME (Automatic Certificate Management Environment) server, such as a public certificate authority. The server checks that you control the name before it signs.
- `vault` and `venafi` use outside signing services.

The playground issuer is a ClusterIssuer of type `ca`. It looks like this:

```yaml
apiVersion: cert-manager.io/v1
kind: ClusterIssuer
metadata:
  name: starfleet-ca
spec:
  ca:
    secretName: starfleet-ca
```

Clients trust certificates from this issuer only if they hold its CA certificate. A browser does not. For a public name, you would use an ACME issuer instead, because clients already trust the public roots.

## The chain of objects

An issuer on its own does nothing. cert-manager starts to work when you create a Certificate. It then takes these steps:

1. It reads the Certificate: the host names, the key settings, the lifetime, the issuer and the name of the target Secret.
2. It creates a private key.
3. It creates a **CertificateRequest**. This object holds a signing request with the public key and the names.
4. The issuer signs the request. A CA issuer signs right away. For an ACME issuer, cert-manager also creates an Order and one Challenge for each name, and the server signs after the challenges succeed.
5. cert-manager writes the signed certificate and the key into the Secret named in the Certificate. It then sets the condition `Ready` on the Certificate to `True`.

Each object in the chain has its own status and events. A fault therefore shows up on the object where it happened.

A Certificate that you write by hand looks like this:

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

To create Certificates for Gateways, cert-manager must have its Gateway API support switched on. You switch it on in the controller configuration, a file of kind `ControllerConfiguration` with the API version `controller.config.cert-manager.io/v1alpha1`.

In cert-manager v1.21, the setting is `gatewayAPI.enabled: true`. Older releases used `enableGatewayAPI: true`. That field is deprecated in v1.21, but it still works. With Helm, you set the new field through the chart values:

```sh
helm upgrade --install cert-manager jetstack/cert-manager --namespace cert-manager --create-namespace \
  --set crds.enabled=true \
  --set config.apiVersion=controller.config.cert-manager.io/v1alpha1 \
  --set config.kind=ControllerConfiguration \
  --set config.gatewayAPI.enabled=true
```

The controller flag `--enable-gateway-api` does the same job. The playground is already installed this way.

The Gateway API CRDs (custom resource definitions) must exist before the cert-manager controller starts. Install Envoy Gateway first, or restart cert-manager after the CRDs are in place. Without the support, cert-manager ignores the annotation described next, and nothing is issued.

## The annotation

With the support on, you add one annotation to the Gateway, and cert-manager creates the Certificates for it. This Gateway asks the ClusterIssuer `starfleet-ca` for a certificate for `bridge.example.test`.

Save this as `gateway-bridge.yaml`:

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

Apply it:

```sh
kubectl apply -f gateway-bridge.yaml
```

Then watch cert-manager build the chain:

```sh
kubectl -n starfleet get certificate,certificaterequest,secret
```

A Certificate named `bridge-tls` appears with `READY` set to `True`. A CertificateRequest and the Secret `bridge-tls` appear next to it.

![Diagram: How cert-manager issues a certificate for a Gateway listener](images/gateway-shim-flow.svg)

The drawing shows the chain from the annotation on the Gateway, through the Certificate, the CertificateRequest and the ClusterIssuer, to the Secret that the listener reads.

The annotation `cert-manager.io/cluster-issuer` names a ClusterIssuer. The annotation `cert-manager.io/issuer` names an Issuer in the namespace of the Gateway. For each listener that follows the rules below, cert-manager creates a Certificate in the namespace of the Gateway. The Certificate uses the listener host name as its DNS name. It takes the name of the Secret in `certificateRefs` as both its own name and its Secret name.

A listener must follow these rules:

- It must have a `hostname`, because the certificate needs a name.
- It must have `tls.mode: Terminate` and a `certificateRefs` entry. The first entry names the Secret.
- A wildcard host name is allowed and gives a wildcard certificate.

Listeners that name the same Secret share one Certificate. cert-manager v1.21 also adds the annotation `cert-manager.io/ignore-tls-listeners` to leave chosen listeners out.

Other annotations on the Gateway shape the Certificate:

- `cert-manager.io/issuer-kind` and `cert-manager.io/issuer-group` select an issuer from another project, outside the cert-manager API group.
- `cert-manager.io/common-name` sets the common name of the certificate.
- `cert-manager.io/duration` and `cert-manager.io/renew-before` set the lifetime and the renewal time.
- `cert-manager.io/private-key-algorithm` sets the key type.
- `cert-manager.io/revision-history-limit` sets how many old CertificateRequests cert-manager keeps.

The Certificate that cert-manager creates has the Gateway as its owner. If you delete the Gateway, Kubernetes deletes the Certificate too. The Secret stays.

## Proving the certificate

The chain is complete only when a client gets the new certificate. The listener still needs a route that sends requests to the Service `probe`.

Save this as `httproute-bridge.yaml`:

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

Apply it:

```sh
kubectl apply -f httproute-bridge.yaml
```

Then send a request from `shuttle` with `-v` and read the issuer of the certificate:

```sh
GATEWAY_ADDRESS=$(kubectl -n envoy-gateway-system get svc \
  -l gateway.envoyproxy.io/owning-gateway-name=bridge,gateway.envoyproxy.io/owning-gateway-namespace=starfleet \
  -o jsonpath='{.items[0].spec.clusterIP}')
kubectl -n starfleet exec shuttle -- curl -skv -m 8 --resolve bridge.example.test:443:$GATEWAY_ADDRESS \
  https://bridge.example.test/healthz 2>&1 | grep -i -E 'subject|issuer'
```

The issuer line names `starfleet-ca`. The `-k` option is still needed, because `shuttle` does not hold the private CA certificate.

An Issuer or ClusterIssuer describes where certificates come from. A Certificate makes cert-manager create a CertificateRequest, and the result lands in a Secret. With the Gateway API support on, one annotation on a Gateway makes cert-manager create the Certificate for each HTTPS listener that has a host name and a Secret name. The next step is to keep that Secret safe in its own namespace and to know what to do when the chain breaks.

## Common pitfalls

> [!WARNING]
> - **Naming a ClusterIssuer in `cert-manager.io/issuer`.** The two annotations are separate, and each looks for its own kind.
> - **Leaving out the listener host name.** cert-manager skips the listener and records an event.
> - **Expecting clients to trust a private CA.** Give the CA certificate to the clients.
> - **Putting the CA Secret of a ClusterIssuer in an application namespace.** cert-manager looks for it in `cert-manager`.
> - **Deleting the Gateway and expecting the Secret to go too.** The Certificate goes, and the Secret stays.
