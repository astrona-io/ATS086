# Prove Encryption With tcpdump — Solution

You solve this lab with two packet captures on the `probe` node and one ConfigMap. Keep `astrona submit --watch` running in a second terminal: it grades the lab again and again while you work and records nothing. Each check below turns green as you finish its task.

## Step 1: look at the starting state

```sh
kubectl -n starfleet-086-020-03-02 get pods -o wide
kubectl -n kube-system exec ds/cilium -c cilium-agent -- cilium-dbg status | grep Encryption
```

`shuttle` and `relay` run on one node, `probe` and `beacon` on the other. The `IP` column of `relay` and `beacon` is a node address, because both use the host network. The status line names `Wireguard` and `NodeEncryption: Disabled`.

## Step 2: get tcpdump onto the probe node

The Cilium agent runs in the host network of its node, so a capture in the agent container sees the interfaces of the node. Find the agent on the `probe` node and install `tcpdump` there:

```sh
PROBE_NODE=$(kubectl -n starfleet-086-020-03-02 get pods -l app=probe -o jsonpath='{.items[0].spec.nodeName}')
AGENT=$(kubectl -n kube-system get pods -l k8s-app=cilium --field-selector spec.nodeName="$PROBE_NODE" -o name)
kubectl -n kube-system exec "$AGENT" -c cilium-agent -- sh -c 'apt-get update && apt-get -y install tcpdump'
```

## Step 3: find the WireGuard port (check `wireguard-port`)

The status line names the port that WireGuard listens on:

```sh
kubectl -n kube-system exec "$AGENT" -c cilium-agent -- cilium-dbg status | grep Encryption
```

The line shows `Port: 51871`. Prove it on the wire: capture on `eth0`, the node interface, for 10 seconds:

```sh
kubectl -n kube-system exec "$AGENT" -c cilium-agent -- timeout 10 tcpdump -n -i eth0 udp port 51871
```

The capture shows UDP packets between the two node addresses on port 51871. They carry the `shuttle` requests, and their payload cannot be read.

## Step 4: find the plain flow (checks `plain-flow` and `flight-code`)

`shuttle` calls a pod, so its requests go through WireGuard. `relay` calls `beacon`, and both run in the host network, so the requests go from one node address to the other. Without node encryption, Cilium does not encrypt traffic between node addresses: it leaves `eth0` as plain TCP on the port of `beacon`, 7070. `-A` prints each packet as text:

```sh
kubectl -n kube-system exec "$AGENT" -c cilium-agent -- timeout 10 tcpdump -n -A -i eth0 tcp port 7070
```

The output shows the HTTP requests in plain text. Their source address is the address of the other node, the address of `relay`, and each has a line `X-Flight-Code: <code>`. Note the code.

## Step 5: write the report (checks `wireguard-port`, `plain-flow` and `flight-code`)

Save this as `configmap-capture-report.yaml`, with `<FLIGHT_CODE>` replaced by the code from the capture:

```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: capture-report
  namespace: starfleet-086-020-03-02
data:
  wireguard-port: "51871"
  plain-client: relay
  plain-port: "7070"
  flight-code: "<FLIGHT_CODE>"
```

Apply it:

```sh
kubectl apply -f configmap-capture-report.yaml
```

## Step 6: submit

When `astrona submit --watch` shows every check passing, stop it and run `astrona submit`. This grades the lab for real, ends the attempt and removes the lab.

## Common pitfalls

> [!WARNING]
> Do not capture on `cilium_wg0`. Packets on that interface are the plain packets before encryption, so they say nothing about the wire.
>
> Do not expect `relay` traffic in a VXLAN capture on UDP 8472. With WireGuard in tunnel mode, Cilium encrypts the traffic that it sends through the tunnel. Only traffic between node addresses stays outside WireGuard while node encryption is off.
>
> Do not turn on node encryption to "fix" the plain flow. The task is to record the starting state, and the check rejects a changed release.
