# Rotate The IPsec Key — Solution

You solve this lab by replacing the key line in one Secret. Keep `astrona submit --watch` running in a second terminal: it grades the lab again and again while you work and records nothing. Each check below turns green as you finish its task.

## Step 1: look at the starting state

Read the current key line and the IPsec states:

```sh
kubectl -n kube-system get secret cilium-ipsec-keys -o jsonpath='{.data.keys}' | base64 -d; echo
kubectl -n kube-system exec ds/cilium -c cilium-agent -- ip xfrm state | grep spi
```

The key line starts with `3+ rfc4106(gcm(aes))`, and the states show `spi 0x00000003`.

## Step 2: write the next key (check `new-key`)

A rotation writes a new key line with the next key ID. Keep the algorithm, the size and the plus sign, and create new key material. Key IDs run from 1 to 15; after 15 the next ID is 1.

`--dry-run=client -o yaml` builds the Secret on your machine and `kubectl apply` replaces the old one in place:

```sh
IPSEC_KEY=$(python3 -c 'import secrets; print(secrets.token_hex(20))')
kubectl -n kube-system create secret generic cilium-ipsec-keys --from-literal=keys="4+ rfc4106(gcm(aes)) $IPSEC_KEY 128" --dry-run=client -o yaml | kubectl apply -f -
```

Check the new line:

```sh
kubectl -n kube-system get secret cilium-ipsec-keys -o jsonpath='{.data.keys}' | base64 -d; echo
```

## Step 3: watch the agents install the key (check `agents-new-spi`)

The agents watch the mounted Secret. When the file changes, each agent installs IPsec states for the new key ID and keeps the old states until `encryption.ipsec.keyRotationDuration` (5 minutes by default) has passed, so packets in flight still decrypt. No restart is needed. Kubernetes updates the mounted file within about a minute.

```sh
for pod in $(kubectl -n kube-system get pods -l k8s-app=cilium -o name); do
  kubectl -n kube-system exec "$pod" -c cilium-agent -- ip xfrm state | grep spi | sort -u
done
```

Every node shows states with `spi 0x00000004`, next to the old `spi 0x00000003` for a few minutes.

## Step 4: test the traffic (check `traffic-kept`)

```sh
kubectl -n kube-system exec ds/cilium -c cilium-agent -- cilium-dbg encrypt status
kubectl -n starfleet-086-020-02-03 exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet-086-020-02-03:9898/healthz
```

The status shows `Encryption: IPsec`, and the request prints `200`.

## Step 5: submit

When `astrona submit --watch` shows every check passing, stop it and run `astrona submit`. This grades the lab for real, ends the attempt and removes the lab.

## Common pitfalls

> [!WARNING]
> Do not keep key ID 3 with new material. The agents tell keys apart by ID; a new key with the same ID breaks traffic between nodes that have the old and the new key.
>
> Do not reuse the old key material with ID 4. The check compares it with the starting key.
>
> Do not delete the Secret and create it again, and do not restart the agents. A deleted Secret leaves the agents without a key, and the rotation needs no restart.
