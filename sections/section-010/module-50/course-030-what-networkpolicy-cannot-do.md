# What NetworkPolicy Cannot Do

NetworkPolicy is deliberately small. It allows connections between pods, namespaces and address ranges on given ports, and nothing else. The Kubernetes documentation keeps a list of requirements it does not cover. Knowing the list saves time: when a requirement is on it, no clever selector will meet it, and you need a different tool.

![Diagram: NetworkPolicy in the middle covers pods, namespaces, IP blocks and ports with allow rules only; Cilium policies, a service mesh, Hubble and ClusterNetworkPolicy each fill some of its gaps](images/what-fills-the-gaps.svg)

## The gaps, and what fills each one

Each item below is one thing NetworkPolicy cannot do, followed by the tool that does it.

**Force traffic through a common gateway.** A policy cannot make every connection pass a proxy or a gateway. A service mesh does this, because it puts a proxy in the path of every connection it manages.

**Anything about TLS.** A policy cannot require encryption, check a certificate or terminate TLS. A service mesh adds mutual TLS between workloads, and an ingress controller or a Gateway terminates TLS at the edge of the cluster.

**Select nodes by their Kubernetes identity.** A policy can name a node address with an `ipBlock`, but it cannot select nodes by name or label. Cilium policies can, with node selectors and the `host` and `remote-node` entities.

**Select a Service by name.** A policy selects pods and namespaces by label, never a Service. Select the pods behind the Service. Cilium policies can also select a Service in their egress rules.

**Policy requests handled by a third party.** The API has no way for one team to ask for a policy and another team or system to grant it. Such a workflow belongs to the tools around the cluster, such as a review in Git or an admission controller that checks new policies.

**Default policies for every namespace.** Each NetworkPolicy lives in one namespace, so a rule for all namespaces has to be copied into each one. ClusterNetworkPolicy and the cluster-wide CiliumClusterwideNetworkPolicy apply one object to every namespace.

**Query policies and test reachability.** The API cannot answer "can pod A reach pod B?" without sending traffic. Plugin tools and policy editors do this. With Cilium, Hubble shows what really happened to each flow.

**Log security events.** A policy cannot log a dropped or an allowed connection. Hubble records every flow that Cilium handles, with the verdict and the policy that decided it.

**Deny explicitly.** Rules only allow. There is no deny rule and no rule order. CiliumNetworkPolicy has `ingressDeny` and `egressDeny` rules, and ClusterNetworkPolicy has a `Deny` action.

**Block loopback or the own node.** A pod cannot block traffic to `localhost`, and it cannot block traffic from the node it runs on, because the kubelet needs that path for its probes. No policy fills this gap. It is part of how a node works.

## Layer 7 is a gap too

NetworkPolicy works on layers 3 and 4. It cannot allow `GET /healthz` and block `POST /admin` on the same port, and it cannot allow a DNS name such as `api.example.com`. CiliumNetworkPolicy fills both: it has HTTP rules that match methods, paths and headers, and DNS rules that allow names instead of addresses. A service mesh can also apply rules per HTTP request, together with the identity from its mutual TLS.

## What you know now

NetworkPolicy allows connections at layers 3 and 4, and that is all. A requirement for a gateway, TLS, node identity, Service names, a request workflow, cluster-wide defaults, reachability queries, logging, explicit deny, layer 7 matching or DNS names needs another tool. Cilium policies and Hubble fill most of these gaps in this course, a service mesh fills TLS and identity, and ClusterNetworkPolicy fills the cluster-wide defaults.

## Common pitfalls

> [!WARNING]
> Do not try to express a deny with clever selectors. Use a policy kind that has a deny action.
>
> Do not expect a NetworkPolicy log. The API has none, and the record comes from the plugin.
>
> Do not write a rule for a Service name or a DNS name in a NetworkPolicy. Select the pods, or use a policy kind that understands names.
