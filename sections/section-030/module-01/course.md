---
draft: true
exam_objectives:
- Managing TLS Certificates for Gateway API
---
# Terminating TLS On A Gateway

Clients that reach a service from outside the cluster expect HTTPS (Hypertext Transfer Protocol Secure). Somewhere on the path, a component must hold the private key and the certificate, perform the TLS (Transport Layer Security) handshake and pass plain requests on to the application. In the Gateway API, that component is the Gateway, and the listener of the Gateway holds the reference to the certificate.

This module explains how a Gateway terminates TLS: which fields of a listener control it, how the certificate is stored in a Secret, how a route attaches to the listener and how the controller reports problems. The module uses Envoy Gateway as the implementation, but the fields belong to the Gateway API and are the same for other implementations.

The module has four parts. The first part explains the listener, the TLS modes, the Secret format and the route. The second part shows how to test a Gateway from inside the cluster, how to read its status and how to find the usual faults. A graded lab follows the second part. The third part reads the status conditions of the Gateway and its listeners, and the fourth part limits which routes and namespaces a listener accepts. The summary closes the module.

## Learning objectives

After this module you can:

- Name the resources of a basic Gateway API setup: GatewayClass, Gateway, listener and HTTPRoute.
- Write an HTTPS listener with `tls.mode: Terminate` and `certificateRefs`.
- Describe the Secret type and the keys that a certificate reference needs.
- Explain the difference between terminating TLS and passing it through.
- Attach an HTTPRoute to a listener with a parent reference and a hostname.
- Read the Gateway and listener conditions to find a broken certificate reference.
- Test a listener with `curl --resolve` and read the certificate that it presents.

## Before you start

You need to know what a Service, a Secret and a namespace are, and what a TLS certificate and a private key are.

Your playground is a kind cluster with Envoy Gateway v1.9.3. The Helm chart installs the Gateway API custom resource definitions (CRDs) and the controller. The cluster has these objects:

| Namespace | Object | What it is |
| --- | --- | --- |
| cluster | GatewayClass `eg` | Tells Envoy Gateway to manage Gateways of this class |
| `starfleet` | Deployment `probe` and Service `probe` | A small HTTP server on port 9898 |
| `starfleet` | Pod `shuttle` | A client pod with `curl` |
| `starfleet` | Secret `bridge-tls` | A self-signed certificate for `bridge.example.test` |

Launch the playground:

<!-- astrona:playground -->

Check the starting state:

```sh
kubectl get gatewayclass eg
kubectl -n starfleet get secret bridge-tls
kubectl -n starfleet get gateway,httproute
```

The GatewayClass shows as accepted. The Secret exists, and no Gateway or route exists yet.

## Terms used in this module

- **GatewayClass** names the controller that implements the Gateways of this class.
- **Gateway** is a request for a load balancer, with one or more listeners.
- **Listener** is a port, a protocol and, optionally, a hostname and TLS settings on a Gateway.
- **HTTPRoute** maps HTTP requests that arrive at a listener to backend Services.
- **Terminate** is the TLS mode in which the Gateway ends the TLS session and forwards plain traffic.
- **SNI (Server Name Indication)** is the host name that the client sends in the TLS handshake.

## What you will have built at the end

At the end of the module, a Gateway listens on port 443 for `bridge.example.test`. It presents the certificate from the Secret `bridge-tls`, and an HTTPRoute sends the decrypted requests to the Service `probe`. A request from `shuttle` returns `200`.

## How to work with the playground

The playground is a disposable cluster. Nothing you do in it affects another environment, and it is removed when you finish the module. This means you can make mistakes on purpose and learn from the result.

Work in this order:

1. Read the module text first, so that the terms are known before you type a command.
2. Connect `kubectl` to the playground cluster with the kubeconfig that Astrona prints for it.
3. Check the starting state before you change anything. Write down what you see, so that you can compare it later.
4. Make one change at a time. After each change, run the command that shows its effect.
5. Save every configuration to a file first, then apply the file. A saved file can be read again, changed and applied again.
6. When something does not work, read the object with `kubectl describe` and the events at the end of its output before you guess.

The playground has no task and no grading. A graded lab follows the module and uses a separate environment. In the lab, a validation script checks the result with the same kind of commands that you use here.

## Why the order matters

Network and security settings often fail silently. A policy that has a typo in a label still applies, and it selects nothing. A tunnel that is configured but blocked by a firewall still shows a correct configuration. For this reason, each part ends with a check that shows the effect of the change and not only the setting. Get used to proving the effect with a request, a status line or a log line, because a configuration file alone proves nothing.

## Common pitfalls

- Creating a Gateway without a GatewayClass that a controller manages. The Gateway stays pending.
- Storing the certificate in a Secret of the wrong type.
- Forgetting the hostname on the route, so that it does not match the listener.
- Testing with the wrong host name, so that the handshake picks no certificate.
