# Enable IPsec Encryption — Solution

You solve this lab with one Secret, one Helm upgrade and a restart of the agents. Keep `astrona submit --watch` running in a second terminal: it grades the lab again and again while you work and records nothing. Each check below turns green as you finish its task.

## Step 1: look at the starting state

```sh
kubectl -n starfleet-086-020-02-02 get pods -o wide
kubectl -n kube-system get secret cilium-ipsec-keys
kubectl -n kube-system exec ds/cilium -c cilium-agent -- cilium-dbg encrypt status
```

The Secret does not exist yet, and the agents report `Disabled`.

## Step 2: create the key Secret (check `ipsec-secret`)

The agents read the key from the Secret `cilium-ipsec-keys` when they start, so the Secret must exist first. The key line has four fields: the key ID with a plus sign, the algorithm, the key in hexadecimal and the size in bits of the integrity check value (ICV). The plus sign tells Cilium to derive a separate key for every pair of nodes.

Create 20 random bytes as 40 hexadecimal characters, then create the Secret:

```sh
IPSEC_KEY=$(python3 -c 'import secrets; print(secrets.token_hex(20))')
kubectl -n kube-system create secret generic cilium-ipsec-keys --from-literal=keys="3+ rfc4106(gcm(aes)) $IPSEC_KEY 128"
```

The Secret holds a random key, so it is created from the command line, not from a saved file. Check the key line:

```sh
kubectl -n kube-system get secret cilium-ipsec-keys -o jsonpath='{.data.keys}' | base64 -d; echo
```

## Step 3: enable IPsec in the release (check `ipsec-config`)

Save this as `values-cilium.yaml`:

```yaml
encryption:
  enabled: true
  type: ipsec
```

Upgrade the release and keep the other values:

```sh
helm repo add cilium https://helm.cilium.io
helm upgrade cilium cilium/cilium --version 1.21.0-pre.4 --namespace kube-system --reuse-values --values values-cilium.yaml --wait --timeout 300s
kubectl -n kube-system get configmap cilium-config -o jsonpath='{.data.enable-ipsec}{"\n"}'
```

The last command prints `true`.

## Step 4: restart the agents (check `agents-ipsec`)

```sh
kubectl -n kube-system rollout restart daemonset/cilium
kubectl -n kube-system rollout status daemonset/cilium --timeout=300s
for pod in $(kubectl -n kube-system get pods -l k8s-app=cilium -o name); do
  kubectl -n kube-system exec "$pod" -c cilium-agent -- cilium-dbg encrypt status
done
```

Each agent shows `Encryption: IPsec` and a `Keys in use:` line with at least one key.

## Step 5: check the IPsec states and the traffic (check `cross-node-esp`)

The kernel holds the IPsec states. Their SPI (Security Parameter Index) is the key ID, so key 3 shows as `spi 0x00000003`. The agent runs in the host network, so `ip xfrm state` in the agent shows the states of the node:

```sh
kubectl -n kube-system exec ds/cilium -c cilium-agent -- ip xfrm state | grep spi
kubectl -n starfleet-086-020-02-02 exec shuttle -- curl -s -m 5 -o /dev/null -w '%{http_code}\n' http://probe.starfleet-086-020-02-02:9898/healthz
```

The states show `proto esp spi 0x00000003`, and the request prints `200`.

## Step 6: submit

When `astrona submit --watch` shows every check passing, stop it and run `astrona submit`. This grades the lab for real, ends the attempt and removes the lab.

## Common pitfalls

> [!WARNING]
> Do not forget the plus sign after the key ID. Without it, every pair of nodes shares the same key, and the check rejects the line.
>
> Do not write the key as 32 hexadecimal characters. AES-GCM with this format needs 20 bytes: 16 bytes of key and 4 bytes of salt.
>
> Do not create the Secret after the restart. The agents need it when they start with IPsec.
