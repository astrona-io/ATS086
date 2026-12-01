# Checking The Served Certificate

A client that reports a certificate error does not tell you which certificate it received. The Gateway status shows whether a listener found its Secret, but not what a client sees on the wire. This page shows how to read the served certificate with `openssl` and `curl`, and how to match each symptom to its cause.

## Reach the proxy from your machine

The proxy Service has no address outside the cluster. The command `kubectl port-forward` opens a local port that forwards to a Service inside the cluster. First, find the name of the proxy Service for the Gateway `bridge`:

```sh
kubectl -n envoy-gateway-system get svc -l gateway.envoyproxy.io/owning-gateway-name=bridge,gateway.envoyproxy.io/owning-gateway-namespace=starfleet
```

Then forward local port 8443 to port 443 of that Service. Replace `<PROXY-SERVICE>` with the name from the previous command, and keep this command running in its own terminal:

```sh
kubectl -n envoy-gateway-system port-forward svc/<PROXY-SERVICE> 8443:443
```

## Read the certificate with openssl

The command `openssl s_client` opens a TLS connection and prints the handshake. The option `-servername` sets the SNI (Server Name Indication) name, so the proxy picks the listener for that name. The second `openssl` command reads the certificate from the output and prints its main fields:

```sh
openssl s_client -connect 127.0.0.1:8443 -servername bridge.example.test </dev/null 2>/dev/null | openssl x509 -noout -subject -issuer -dates -ext subjectAltName
```

The output shows four things:

- `subject` is the name the certificate was issued to.
- `issuer` is the certificate authority (CA) that signed it. A CA is the party whose signature a client trusts. For a self-signed certificate, the subject and the issuer are the same.
- `notBefore` and `notAfter` are the dates between which the certificate is valid.
- `X509v3 Subject Alternative Name` lists the host names the certificate is valid for. The name the client asked for must be in this list.

Run the command again with `-servername scout.example.test`. If the Gateway has a listener for that name, the output shows the `scout-tls` certificate instead. This proves that the proxy picks the certificate by SNI.

![Diagram: openssl s_client sends an SNI name through the port-forward and prints the certificate fields](images/served-certificate-check.svg)

The diagram shows the path of the check and the fields that answer each question.

## Check the result with curl

`curl` checks the certificate the same way a browser does. The option `-k` skips that check, so the request can succeed with a self-signed certificate. The write-out variable `ssl_verify_result` still reports what the check found:

```sh
curl -sk --resolve bridge.example.test:8443:127.0.0.1 -o /dev/null -w '%{http_code} %{ssl_verify_result}\n' https://bridge.example.test:8443/healthz
```

The first number is the HTTP status code. The second number is the result of the certificate check. `0` means the certificate verified. Any other number is an `openssl` error code. With the self-signed playground certificate, expect a value other than `0`, because no CA that `curl` trusts signed it. To make the check pass, give `curl` the certificate to trust with `--cacert <file>` and remove `-k`.

## Match the symptom to the cause

Most certificate problems fall into four groups:

- **Name mismatch.** The client asked for a name that is not in the SANs (subject alternative names). Compare the name in `-servername` with the `Subject Alternative Name` list.
- **Expired.** The current date is after `notAfter`. Renew the certificate and update the Secret.
- **Unknown issuer.** The client does not trust the CA that signed the certificate. Give the client the CA certificate, or use a certificate signed by a CA it trusts.
- **Handshake reset with no certificate.** The proxy has no certificate for that port and name. Check the `ResolvedRefs` condition of each listener and make sure the client sends an SNI name.

You can now read the certificate a client receives and name the cause of each common error. The proxy sends the certificate from the Secret, so a fix always starts with the Secret or the listener that references it.

## Common pitfalls

> [!WARNING]
> - **Leaving out `-servername`.** `openssl s_client` then sends no SNI name, and the proxy may send no certificate or the wrong one.
> - **Treating `-k` as a passed check.** The request succeeds, but `ssl_verify_result` still shows the error a real client would get.
> - **Reading a stale port-forward.** A port-forward stops when the proxy pod restarts. Start it again after a Gateway change.
> - **Fixing the listener when the Secret is wrong.** The served certificate comes from the Secret, so check its SANs and dates first.
