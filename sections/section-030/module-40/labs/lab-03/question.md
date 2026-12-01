# Require Client Certificates At The Gateway

In namespace `starfleet-086-030-04-03`, the Gateway `bridge` serves `https://bridge.example.test` with the Secret `bridge-tls`, through the HTTPRoute `bridge`. Only clients with a certificate from the client CA may connect. The ConfigMap `client-ca` holds that CA in the key `ca.crt`, and the pod `shuttle` has a client certificate in `/etc/shuttle-client`.

1. Configure the Gateway `bridge` to validate client certificates on its HTTPS listeners with the ConfigMap `client-ca`, allowing only valid certificates. Use the Gateway API field for every listener, not a policy of Envoy Gateway.
2. The Gateway and its listener `https` must stay programmed, with every reference resolved.
3. A request from `shuttle` without a client certificate must not get HTTP 200.
4. A request from `shuttle` with `/etc/shuttle-client/tls.crt` and `/etc/shuttle-client/tls.key` must get HTTP 200 from `https://bridge.example.test/healthz`, trusting the server with `/etc/bridge-ca/ca.crt`.

Keep the listener `https` as it is, and do not change the route, the Secrets, the ConfigMaps or the workloads.
