---
draft: true
exam_objectives:
- Managing TLS Certificates for Gateway API
---
# Checking The Served Certificate

When a client reports a certificate error, the first question is which certificate the Gateway actually serves. This part uses `openssl s_client` and `curl` from a pod to see the served certificate, its names and its dates, and matches each symptom to a cause.

## Reading the certificate

The tool `openssl s_client` opens a TLS connection and prints the certificate chain. The playground client image has `curl` and no `openssl`, so run the check from the host, through a port forward to the proxy. First find the proxy Service.

<!-- astrona:playground:renew -->

```sh
kubectl -n envoy-gateway-system get svc -l gateway.envoyproxy.io/owning-gateway-name=bridge,gateway.envoyproxy.io/owning-gateway-namespace=starfleet
```

Forward a local port to it. The command runs until you stop it, so use a second terminal.

```sh
kubectl -n envoy-gateway-system port-forward svc/<PROXY-SERVICE> 8443:443
```

Replace `<PROXY-SERVICE>` with the name from the first command. Then read the certificate.

```sh
openssl s_client -connect 127.0.0.1:8443 -servername bridge.example.test </dev/null 2>/dev/null | openssl x509 -noout -subject -issuer -dates -ext subjectAltName
```

The option `-servername` sends the SNI value. The output shows the subject, the issuer, the start and end dates, and the alternative names. Compare the alternative names with the host name that clients use.

## With curl

The `curl` command can print the result of the check without extra tools.

```sh
curl -sk --resolve bridge.example.test:8443:127.0.0.1 -o /dev/null -w '%{http_code} %{ssl_verify_result}\n' https://bridge.example.test:8443/healthz
```

The option `-k` ignores a failed verification so that the request completes, and `ssl_verify_result` prints the verification result. A value of `0` means that the certificate verified. The self-signed certificate of the playground prints another number.

## Symptoms and causes

- **Name mismatch.** The alternative names do not contain the host name. The Secret holds the certificate of another site.
- **Expired certificate.** The end date is in the past. cert-manager did not renew, so check the Certificate status.
- **Unknown issuer.** The issuer is not trusted by the client. A private CA must be added to the client trust store.
- **Connection reset on the handshake.** The listener could not use its Secret. Read the listener condition `ResolvedRefs` on the Gateway.

Always check the Gateway status first. It names the listener and the reason, which is faster than a packet capture.

## What you know now

`openssl s_client` with `-servername` shows the served certificate for one host name. `curl` reports the verification result. Four symptoms cover most failures, and the Gateway listener status names the reference problems.

## Common pitfalls

> [!WARNING]
> - **Forgetting `-servername`.** The proxy may serve a different certificate without the SNI value.
> - **Using `-k` and trusting a 200.** `-k` skips verification, so read `ssl_verify_result`.
> - **Leaving the port forward open.** Stop it when the check is done.
