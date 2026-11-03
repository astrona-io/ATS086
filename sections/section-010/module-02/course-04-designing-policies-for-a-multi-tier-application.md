---
draft: true
exam_objectives:
- Securing Traffic with Network Policies
---
# Designing Policies For A Multi-Tier Application

Writing one policy is easy. Writing a set of policies that protects a real application, and that a team can still read a year later, needs a method. This part gives a method: list the flows first, write one small policy per flow, add the default deny last, and test the matrix.

## Start from the flows, not from the YAML

A multi-tier application has a fixed set of connections. In the playground the example is small: the `shuttle` client calls the `probe` Service on port 9898, and everything else must stay blocked. In a real application the same list has more rows, and every row is a flow that needs a rule.

Write the flows in a table before you write any YAML.

| From | To | Port | Direction rule needed |
| --- | --- | --- | --- |
| `shuttle` | `probe` | TCP 9898 | egress on `shuttle`, ingress on `probe` |
| any pod in `starfleet` | CoreDNS | UDP and TCP 53 | egress |
| pods in `starfleet` | other pods in `starfleet` | none | nothing, denied |

A flow that crosses two pods needs an egress rule at the client and an ingress rule at the server when both directions are isolated. A flow inside the cluster that is not in the table stays blocked, which is the goal.

## One policy per flow

Give each flow its own NetworkPolicy and name it after the flow, such as `allow-shuttle-to-probe` and `allow-dns-egress`. A policy with one `from` entry and one port is easy to review. A policy that mixes five flows is hard to change, because removing one flow means editing a shared object.

Since policies only add, a set of small policies has the same effect as one large policy with many rules. Small policies are safer to change, and `kubectl get networkpolicy` shows the whole design as a list of names.

## Order of work

The order below keeps the application running while you tighten it.

1. List the flows and record the current behaviour with the test matrix.
2. Write and apply all allow policies first. At this point nothing is blocked yet, because no pod is isolated for the directions you allow, except the pods that an allow policy selects with an ingress or egress type.
3. Apply the default deny policy last.
4. Run the matrix again and fix every failure.

Step 2 deserves care. An allow policy that lists `Ingress` in `policyTypes` isolates the pods it selects, so the pods that it selects accept only the listed peers from that moment. Create each allow policy with the full list of clients for its server. If you forget a client, the client fails when you apply the policy, not when you apply the default deny.

Try the order in the playground. Apply the two policies from the earlier parts of the module in this order, and read the policies after each step.

<!-- astrona:playground:renew -->

```sh
kubectl -n starfleet get networkpolicy
kubectl -n starfleet describe networkpolicy
```

The output of `describe` lists the pod selector, the allowed peers, the ports and the policy types of each object. Read it as a check that the policy says what the table says. A line such as `Not affecting egress` tells you that the policy does not isolate egress.

## Control egress in a second step

Ingress policies protect a server from its clients. Egress policies limit what a compromised pod can reach, such as the internet or the metadata service of a cloud provider. Many teams first isolate ingress and add egress rules later, because egress needs more allowances: DNS, the API server, and every outside service.

When you add egress, close it for the whole namespace with a default deny for egress, then add the flows from the table. Do this in a test namespace before production, because a missing flow looks like an application fault.

## Keep the policies reviewable

Put policies in the same Git repository as the application. Use the same labels in the Deployment templates and in the policy selectors, and agree on a small set of label keys, such as `app` and `tier`. A selector that uses a label that no one owns breaks silently when a Deployment changes.

A short comment in the YAML that says which flow a policy opens helps the next reader. The policy object itself shows only selectors, not intent.

## What you know now

A policy set starts as a table of flows. Each flow gets one small policy. Allow policies come first, the default deny follows, and a test matrix confirms the result before and after. Ingress and egress are separate steps with separate risks, and egress needs more allowances.

## Common pitfalls

> [!WARNING]
> - **Applying the default deny before the allow policies.** Every flow breaks at once and the first fault report arrives from users.
> - **Forgetting the egress side of a flow when egress is isolated.** The server accepts the connection, but the client cannot send it.
> - **Putting many flows into one policy.** A change to one flow then needs a review of all the others.
