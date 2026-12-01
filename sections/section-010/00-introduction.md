# Securing traffic with network policies

Every pod in a Kubernetes cluster can reach every other pod, in any namespace, on any port. That is what the network model promises, and it is also what an attacker inside one pod needs. A network policy turns the open network into a set of allowed paths: a namespace closed by default, and narrow rules that open exactly the connections an application uses.

The standard NetworkPolicy API covers pods, namespaces, address ranges and ports. Some requirements reach past it, such as HTTP paths, DNS names, explicit deny rules or a record of what was dropped. In this section, you learn the standard API in depth, where it ends, and how Cilium, the network plugin in every exercise, fills the gaps and shows you what it decided.

## What you will learn

The section moves from the standard API to Cilium and back to the cluster as a whole:

- **The NetworkPolicy Model And Default Deny.** Who enforces a policy, isolation in each direction, default deny and allow-all policies, and how to tell a blocked request from a refused one.
- **Selecting Peers And Ports.** Pod, namespace and address peers, AND and OR inside a rule, namespaces by name, named ports, egress with DNS, and a method for a whole application.
- **Cilium Network Policies And Layer 7 Rules.** CiliumNetworkPolicy with endpoint and entity selectors, deny rules, cluster-wide policies, HTTP rules and DNS name rules.
- **Observing And Troubleshooting Policy.** Enforcement modes, endpoints and identities, Hubble flows and verdicts, audit mode, policy metrics and a method to find a dropped connection.
- **Edge Cases And Cluster-Wide Policies.** Pod start and stop, host networking, existing connections, port ranges, named ports, address exceptions, what NetworkPolicy cannot do, and ClusterNetworkPolicy for rules that span every namespace.

## How this section works

Each module has its own playground: a private `kind` cluster that runs Kubernetes v1.37 with Cilium 1.21.0-pre.4 as the network plugin. Start it from the first page of the module and keep it running while you read, because every page has commands to try.

When a page teaches a skill you can be graded on, a lab comes right after it. A lab gives you a short task in a fresh cluster and checks your result by sending real requests. Each module ends with a summary and a short knowledge check, and the section ends with a capstone lab that locks down a whole namespace.

## By the end of this section

You will be able to:

- explain which component enforces a NetworkPolicy, and why both ends of a connection must allow it;
- close a namespace with default deny for ingress, egress or both, and open single paths with narrow allow rules;
- tell a dropped connection from a refused one and from a Service without endpoints;
- choose between pod, namespace and address peers, and read the difference between one peer item and two;
- select namespaces by name, and write rules with port numbers, port names, port ranges and address exceptions;
- close the egress of a pod and keep name resolution working;
- write CiliumNetworkPolicy rules for entities, deny, HTTP methods and paths, and DNS names;
- read Hubble flows and Cilium endpoint state to find which policy dropped a connection;
- explain what NetworkPolicy cannot do and which tool fills each gap;
- describe how ClusterNetworkPolicy tiers combine with namespace policies.
