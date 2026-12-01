# Terminate TLS On A Gateway

Most traffic that enters a cluster from the outside uses HTTPS. HTTPS is HTTP inside a TLS (Transport Layer Security) session. TLS encrypts the traffic and lets the client check, with a certificate, that it talks to the right server.

Something in the cluster must hold that certificate and its private key. In the Gateway API, that place is usually a Gateway. A Gateway listener can end the TLS session, read the HTTP request and send it on to a Service. This is called TLS termination.

This module shows how a Gateway terminates TLS with a certificate from a Secret. It also shows how to test the result, how to read the status that the controller writes, and how to control which teams may attach routes to a listener that holds a certificate.

## What you will learn

After this module, you can:

- explain what a GatewayClass, a Gateway, a listener and an HTTPRoute each do;
- write an HTTPS listener that terminates TLS with a certificate from a Secret;
- describe the Secret format that a listener needs;
- attach an HTTPRoute to the listener and send a test request with `curl --resolve`;
- read the conditions on the Gateway, the listener and the route, and name the fault from the reason;
- control which namespaces and route kinds may attach to a listener with `allowedRoutes`.

## How the module is laid out

You start with **Gateway Listeners And TLS Termination**, which explains the objects and builds an HTTPS listener and a route. **Testing And Troubleshooting A Listener** then sends a real request through the listener and lists the faults you are most likely to meet. **Gateway And Listener Status Conditions** explains each condition and reason that the controller writes. **Allowed Routes And Namespaces** closes the module with the rules that decide which routes may use the certificate of a listener.

A graded lab lets you build the same setup from a clean start, so you can practise the skill right away.

## Before you start

You should know the Kubernetes basics: pods, Deployments, Services, namespaces and labels. You should be able to use `kubectl get`, `kubectl apply`, `kubectl describe` and `kubectl exec`. It helps to know what a certificate is and that it names one or more hosts.

## Your playground

Your playground is a `kind` cluster that runs Kubernetes v1.37 with Envoy Gateway v1.10.0. Envoy Gateway is a controller that implements the Gateway API with the Envoy proxy. Its Helm chart also installs the Gateway API custom resource definitions (CRDs). The cluster already holds these objects:

| Namespace | Object | What it is |
| --- | --- | --- |
| cluster | GatewayClass `eg` | The class that Envoy Gateway manages |
| `starfleet` | Deployment `probe` and Service `probe` | A small HTTP server on port 9898 |
| `starfleet` | Pod `shuttle` | A client pod with `curl` |
| `starfleet` | Secret `bridge-tls` | A self-signed certificate and key for `bridge.example.test` |

No Gateway and no HTTPRoute exist yet. You create them while you read.

`kubectl` already points at the playground cluster. Start your playground now and keep it running while you read:

<!-- astrona:playground -->
