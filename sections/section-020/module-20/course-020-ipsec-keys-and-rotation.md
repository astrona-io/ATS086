# IPsec Encryption, Keys And Rotation

Cilium can encrypt with IPsec instead of WireGuard. The goal is the same: transparent encryption of pod traffic between nodes. The way to get there is different. With IPsec, you create the key, store it in a Kubernetes Secret and replace it yourself from time to time. This page explains the Secret format, the Helm values, how to see that the agents use the key and how to rotate it.

## Why IPsec exists next to WireGuard

IPsec is older and works on kernels without WireGuard support. It lets you choose the algorithm, and some security rules require a named, approved algorithm. WireGuard has fixed algorithms and needs Linux 5.6 or newer.

The same rule as for WireGuard applies: packets between pods on the same node are not encrypted, because they never leave the node.

## The key Secret

The agents read the pre-shared key from a Secret named `cilium-ipsec-keys` in the namespace where Cilium runs, `kube-system`. The Helm value `encryption.ipsec.secretName` holds this name, and `cilium-ipsec-keys` is its default. The Secret has one key, called `keys`. Its value is one line in this format:

```text
<key-id>+ <algorithm> <key-in-hex> <key-size>
```

Create it like this:

```sh
kubectl create -n kube-system secret generic cilium-ipsec-keys \
  --from-literal=keys="3+ rfc4106(gcm(aes)) $(dd if=/dev/urandom count=20 bs=1 2> /dev/null | xxd -p -c 64) 128"
```

The parts of the line are:

- `3+` is the key ID `3` and a plus sign. The key ID is a number from 1 to 15. The plus sign tells Cilium to derive a separate key for every pair of nodes from this secret. Without it, every node uses the same global key, which Cilium treats as insecure and deprecated.
- `rfc4106(gcm(aes))` is the algorithm: AES (Advanced Encryption Standard) in GCM (Galois/Counter Mode). It encrypts and authenticates in one step.
- The hexadecimal text is the random key material. `dd` reads 20 random bytes, and `xxd` prints them as 40 hexadecimal characters.
- `128` is the size field of the format. For AES-GCM it is the length, in bits, of the integrity check that every packet carries.

Create the Secret before you enable IPsec. An agent that starts with IPsec and finds no key cannot start its datapath.

## Enable IPsec

Save the values in `values-ipsec.yaml`:

```yaml
encryption:
  enabled: true
  type: ipsec
```

The chart default of `encryption.type` is already `ipsec`, but writing it makes the intent clear. Upgrade and restart the agents:

```sh
helm upgrade cilium cilium/cilium --version 1.21.0-pre.4 --namespace kube-system --reuse-values -f values-ipsec.yaml
kubectl -n kube-system rollout restart daemonset/cilium
kubectl -n kube-system rollout status daemonset/cilium --timeout=300s
kubectl -n kube-system get configmap cilium-config -o jsonpath='{.data.enable-ipsec}{"\n"}'
```

The chart sets `enable-ipsec: "true"` in the ConfigMap `cilium-config` and mounts the Secret into the agent pods. The last command prints `true`.

## Check the agents and the kernel state

`cilium-dbg encrypt status` reports IPsec on every agent:

```sh
for pod in $(kubectl -n kube-system get pods -l k8s-app=cilium -o name); do
  kubectl -n kube-system exec "$pod" -c cilium-agent -- cilium-dbg encrypt status
done
```

With IPsec, the output shows `Encryption: IPsec`, the decryption interfaces, `Keys in use:` with the number of keys, the highest sequence number and an error count. The number of errors should stay at zero.

The agent writes the key into the kernel as IPsec states. Each state has an SPI (Security Parameter Index), and Cilium uses the key ID as the SPI. The agent runs in the host network of its node, so it can list the states of that node:

```sh
kubectl -n kube-system exec ds/cilium -c cilium-agent -- ip xfrm state
```

Each state shows `proto esp` and `spi 0x00000003` for key ID 3. When a node shows no state with the key ID of the Secret, its agent has not loaded that key.

## Key rotation

Replace the key from time to time, and at once when the key may have leaked. To rotate, write a new line with the next key ID and new random key material. The key ID goes from 1 to 15. After 15, it starts again at 1. The Cilium documentation reads the current ID and writes the next one in one step:

```sh
KEYID=$(kubectl get secret -n kube-system cilium-ipsec-keys -o go-template --template={{.data.keys}} | base64 -d | grep -oP "^\d+")
if [[ $KEYID -ge 15 ]]; then KEYID=0; fi
data=$(echo "{\"stringData\":{\"keys\":\"$((($KEYID+1)))+ rfc4106(gcm(aes)) $(dd if=/dev/urandom count=20 bs=1 2> /dev/null | xxd -p -c 64) 128\"}}")
kubectl patch secret -n kube-system cilium-ipsec-keys -p="${data}" -v=1
```

`grep -oP` needs GNU grep. On a machine without it, read the line with `kubectl get secret ... | base64 -d`, note the ID and write the next one by hand.

You do not restart the agents. Each agent watches the Secret and installs the new key on its own. The Helm value `encryption.ipsec.keyWatcher` turns this on, and its default is `true`. For a while, every node keeps the old states and the new ones side by side. That way a node that already uses the new key can still talk to a node that has not loaded it yet. The agents remove the old key after `encryption.ipsec.keyRotationDuration`, which defaults to 5 minutes.

![The new key ID appears as a second SPI next to the old one](images/ipsec-key-rotation.svg)

Check the rotation on every node. The states with the new SPI must appear:

```sh
kubectl -n kube-system exec ds/cilium -c cilium-agent -- ip xfrm state | grep spi
```

Three rules apply to rotation:

- Do not rotate the key during a Cilium upgrade or downgrade.
- Keep the algorithm and the key size. Change only the key ID and the key material.
- With Cluster Mesh, rotate the key in every cluster of the mesh.

## Seeing the traffic

IPsec traffic is ESP. It is not TCP or UDP. In native routing mode, a capture on the node interface that filters for ESP shows the encrypted packets:

```sh
tcpdump -n -i eth0 esp
```

Each line shows the two node addresses, the word `ESP`, the SPI and a sequence number. The payload is not readable. In the default tunnel mode, the ESP packets travel inside VXLAN, so on the node interface they look like UDP on port 8472. Capture `esp` on the interface `cilium_vxlan` instead.

## Common pitfalls

> [!WARNING]
> - **Creating the Secret in another namespace.** It must be in the namespace where Cilium runs.
> - **Leaving out the plus sign.** All node pairs then share one global key.
> - **Reusing the key ID in a rotation.** The nodes cannot tell the new key from the old one. Use the next ID.
> - **Restarting the agents to rotate.** The key watcher installs the new key. A restart only interrupts traffic.
> - **Looking for TCP in the capture.** IPsec traffic is ESP.
