# Overview: Issue Gateway Certificates With cert-manager (Playground)

This is a playground, not a lab. It starts a fresh `kind` cluster that runs Kubernetes v1.37.0 with Envoy Gateway v1.10.0 and cert-manager v1.22.0-alpha.0. It creates a private CA (certificate authority) issuer and the example workloads, and then waits. There is no task, no `astrona submit` and no pass or fail.

cert-manager runs with its Gateway API support switched on, through the setting `gatewayAPI.enabled: true` in its controller configuration.

Connect to the cluster first. A kubeconfig is the file that tells `kubectl` which cluster to use and how to log in.

```sh
export KUBECONFIG="$(astrona kubeconfig ats-086-playground-030-02)"
```

## What is in the cluster

| Namespace | Object | What it is |
| --- | --- | --- |
| cluster | GatewayClass `eg` | The class that Envoy Gateway manages |
| `envoy-gateway-system` | EnvoyProxy `edge-proxy` | Makes the proxy Service type `ClusterIP`, because `kind` has no load balancer |
| cluster | ClusterIssuer `starfleet-ca` | Signs certificates with a private CA |
| `starfleet` | Deployment `probe` and Service `probe` | A small HTTP server (podinfo) on port 9898 |
| `starfleet` | Pod `shuttle` | A client pod with `curl` |

## Things to try

- Create a Gateway with the annotation `cert-manager.io/cluster-issuer: starfleet-ca` and an HTTPS listener for `bridge.example.test`.
- Watch cert-manager create the Certificate, the CertificateRequest and the Secret.
- Print the dates of the certificate from its `status` fields.
- Write an HTTPRoute, then send a request from `shuttle` with `curl --resolve` and `-v`, and read the issuer name.
- Move the certificate to its own namespace, and add a ReferenceGrant so that the Gateway may use it.
