# Redirect HTTP To HTTPS On A Gateway

In namespace `starfleet-086-030-03-01`, the Gateway `bridge` serves `bridge.example.test` over HTTPS only, through the HTTPRoute `bridge`. Users who type `http://bridge.example.test` get no answer. Send them to HTTPS.

1. Add a listener `http` to the Gateway `bridge`: protocol HTTP, port 80, host name `bridge.example.test`, routes from the same namespace only. Keep the listener `https`.
2. Create an HTTPRoute `bridge-redirect` that attaches only to the listener `http` and redirects every request to the scheme `https` with status 301. The route must be accepted.
3. A plain HTTP request to `bridge.example.test` must return 301 with a `Location` on `https://bridge.example.test/`.
4. The pod `shuttle` must still get HTTP 200 from `https://bridge.example.test/healthz`, trusting the certificate with `/etc/bridge-ca/ca.crt`.

Do not change the HTTPRoute `bridge`, the Secret or the workloads.
