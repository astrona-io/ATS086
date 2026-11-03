---
draft: true
exam_objectives:
- Securing Traffic with Network Policies
---
# Securing Traffic with Network Policies

This section covers the Kubernetes NetworkPolicy API: how a policy selects pods, how a namespace is closed with default deny, and how narrow allow rules reopen single connections. It also covers peer selection by pod, namespace and address range, port rules and egress rules that keep DNS working. Cilium enforces the policies in the exercises.

Each module has a landing page, two reading parts and a summary. The readings use a private playground for hands-on steps. Each module has one graded lab, and the section ends with a capstone lab and a knowledge check.

## Modules

**The NetworkPolicy Model And Default Deny**

- Explain which component enforces a NetworkPolicy.
- Write podSelector, policyTypes, ingress and egress fields.
- Create default deny policies and narrow allow policies.
- Tell a blocked connection from a Service without endpoints.

**Selecting Peers And Ports**

- Choose between podSelector, namespaceSelector and ipBlock.
- Explain AND and OR inside a from list.
- Write port, endPort and named port rules.
- Write an egress policy that keeps DNS working.

## Labs and quiz

The labs are marked UNTESTED: they passed static checks and have not been run. The capstone lab combines the skills of the section. The quiz has single-choice questions and a pass score of 70 percent.
