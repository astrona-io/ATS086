---
draft: true
exam_objectives:
- Implementing Node and Pod Level Encryption
---
# IPsec Encryption, Keys And Rotation

Cilium can use IPsec instead of WireGuard. The goal is the same: transparent encryption of pod traffic between nodes. The mechanism is different. IPsec needs a key that you create and store in a Kubernetes Secret, and it needs a rotation process that you run. This part explains the Secret format, the Helm values, the rotation steps and the way to see the encrypted packets.

## Why IPsec exists next to WireGuard

IPsec is older and has wide support in Linux kernels, including kernels that have no WireGuard module. It supports a choice of algorithms, and in some environments a security policy demands algorithms that are approved for use. WireGuard has fixed algorithms and a small codebase but needs a recent kernel. The choice depends on the kernel, the policy and the operating experience of the team.

The same rule as for WireGuard holds for IPsec: packets that are destined to the same node from which they were sent are not encrypted, because the raw traffic can be observed on that node anyway.

## The key Secret

The agents read the pre-shared key from a Secret named `cilium-ipsec-keys`. It must be in the same namespace as Cilium, which is `kube-system` in the examples. The Secret has one key. Its value is a line in this format:

```text
key-id encryption-algorithms PSK-in-hex-format key-size
```

The documentation creates it with this command:

```sh
kubectl create -n kube-system secret generic cilium-ipsec-keys \
  --from-literal=keys="3+ rfc4106(gcm(aes)) $(dd if=/dev/urandom count=20 bs=1 2> /dev/null | xxd -p -c 64) 128"
```

The parts of the value are:

- `3+` is the key ID `3` followed by a plus sign. The plus sign is strongly recommended. It makes Cilium derive a separate key for each tunnel from the secret. The older global keys are considered insecure and have been deprecated since version 1.16.
- `rfc4106(gcm(aes))` is the algorithm: AES (Advanced Encryption Standard) in GCM (Galois/Counter Mode), which provides encryption and authentication together.
- The hexadecimal text is the random key material. The command reads 20 random bytes.
- `128` is the key size in bits.

## Enable IPsec

Enable IPsec with Helm values after the Secret exists:

```sh
helm upgrade cilium cilium/cilium --version 1.20.2 --namespace kube-system --reuse-values --set encryption.enabled=true --set encryption.type=ipsec
```

The option `encryption.type` defaults to `ipsec`, so it can be omitted. The chart sets `enable-ipsec: "true"` and `ipsec-key-file` in the ConfigMap `cilium-config`, and it mounts the Secret into the agent pods. Restart the agents and check the status line, which names IPsec.

When Cilium runs in a direct routing configuration, the documentation asks you to set the native routing CIDR (Classless Inter-Domain Routing range) correctly, because the datapath needs it to decide which destinations to encrypt.

## Seeing the traffic

IPsec traffic is ESP, the IP Encapsulating Security Payload. It is not TCP or UDP. A capture on the node network interface that filters for ESP shows the encrypted packets:

```sh
tcpdump -l -n -i eth0 esp
```

The documentation shows lines with the two node addresses, the word `ESP`, an SPI (Security Parameter Index) and a sequence number. The payload is not readable. If the capture shows plain TCP between the pod addresses on the node interface, the traffic is not encrypted.

## Key rotation

Keys should be replaced from time to time. The documentation gives this procedure: patch the Secret with a new key line that has the next key ID. The key ID goes from 1 to 15. After 15 it wraps to 1. The current key ID is read from the Secret, increased by one and written with a new random key.

The agents watch the Secret and, when it changes, install the new key. There is a delay so that all nodes get the new key before the old key is removed. The option `ipsec-key-rotation-duration` controls this delay, and in a large cluster it avoids a burst of work on all nodes at once.

Three rules apply:

- Do not rotate keys during an upgrade or downgrade of Cilium.
- Do not change the key length or the algorithm during a rotation. Cilium delays the change if you try.
- With Cluster Mesh, apply the rotation to all clusters in the mesh.

## Choosing between IPsec and WireGuard

Pick WireGuard when the kernel supports it and no policy requires specific algorithms: there is no secret to create, and the keys are handled by the agents. Pick IPsec when the kernel lacks WireGuard or the policy needs an algorithm choice, and plan the rotation as a recurring task.

## What you know now

IPsec needs the Secret `cilium-ipsec-keys` in `kube-system`, with the line format key ID, algorithm, hexadecimal key and size. The plus sign enables per-tunnel keys. The Helm values are `encryption.enabled=true` and `encryption.type=ipsec`. You see the traffic as ESP on the node interface, and you rotate keys by patching the Secret with the next key ID.

## Checks after enabling IPsec

After the upgrade and the agent restart, check these points on every node:

- The Secret exists and has one key named `keys`.
- The ConfigMap `cilium-config` has `enable-ipsec` set to `true`.
- The agent status line names IPsec and does not report an error about the key file.
- A capture that filters for ESP on the node interface shows packets while pods on different nodes talk to each other.

## Common pitfalls

- Creating the Secret in a namespace other than the one where Cilium runs.
- Leaving out the plus sign and so using the deprecated global key.
- Rotating the key during a Cilium upgrade.
- Looking for TCP or UDP in the capture. IPsec traffic is ESP.
