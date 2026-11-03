# Overview: Issuing Gateway Certificates With cert-manager (Playground)

This is a playground, not a lab. It starts a fresh kind cluster (Kubernetes v1.35.0) with Envoy Gateway v1.9.3 and cert-manager v1.21.3, creates a private CA issuer and the example workloads, and waits. There is no task, no `astrona submit` and no pass or fail.

Connect to it first. A kubeconfig is the file that tells `kubectl` which cluster and credentials to use.

```sh
export KUBECONFIG="$(astrona kubeconfig ats-086-playground-030-02)"
```

## What is in the cluster

| Namespace | Object | What it is |
| --- | --- | --- |
| cluster | GatewayClass `eg` | Managed by Envoy Gateway |
| cluster | ClusterIssuer `starfleet-ca` | Signs certificates with a private CA |
| `starfleet` | Deployment `probe` and Service `probe` | A small HTTP server (podinfo) on port 9898 |
| `starfleet` | Pod `shuttle` | A client pod with `curl` |

## Practice tasks

- Create a Gateway with the annotation `cert-manager.io/cluster-issuer` and an HTTPS listener for `bridge.example.test`.
- Watch cert-manager create the Certificate, the CertificateRequest and the Secret.
- Print the dates of the certificate with its `status` fields.
- Write an HTTPRoute and run `curl --resolve` from `shuttle` with `-v` to read the issuer name.
- Remove the annotation from a copy of the Gateway and compare the result.
