---
draft: true
exam_objectives:
- Managing TLS Certificates for Gateway API
---
# Summary

A Gateway terminates TLS for the applications behind it. The listener holds the reference to the certificate, and routes attach to the listener.

## What you learned

The Gateway API splits the entry point into a GatewayClass that names the controller, a Gateway that lists listeners and routes that point at Services. An HTTPS listener has a port, a hostname and a `tls` block. With `mode: Terminate`, the proxy ends the TLS session and forwards plain traffic. With `mode: Passthrough`, the proxy forwards the encrypted stream by server name and the backend holds the key.

The certificate lives in a Secret of type `kubernetes.io/tls` with the keys `tls.crt` and `tls.key`. The listener references it in `certificateRefs`. By default, the Secret must be in the namespace of the Gateway. A route attaches through `parentRefs`, and the route hostnames must intersect with the listener hostname.

The controller reports the result in conditions. A listener with `ResolvedRefs` false has a bad certificate reference. A test from inside the cluster uses the address of the proxy Service and `--resolve` for the host name. A BackendTLSPolicy adds a second TLS session to the backend.

- Terminate means the proxy holds the private key.
- The Secret type and key names matter.
- The status conditions name the fault.
- Test with the real host name.

The status conditions of a Gateway and each listener, such as `Accepted`, `Programmed` and `ResolvedRefs`, tell which field is wrong. The `allowedRoutes` field of a listener decides which namespaces and route kinds may attach, and the default allows only routes from the namespace of the Gateway.

<!-- astrona:playground:destroy -->
