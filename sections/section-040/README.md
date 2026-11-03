---
draft: true
exam_objectives:
- Implementing Pod-level Authentication and Authorization
---
# Implementing Pod-level Authentication and Authorization

This section covers authentication and authorization between pods. It explains how Istio gives each workload a certificate from its service account, how PeerAuthentication requires mutual TLS, and how AuthorizationPolicy allows or denies requests by caller identity and request attributes. The exercises use Istio in sidecar mode in a kind cluster.

Each module has a landing page, two reading parts and a summary. The readings use a private playground for hands-on steps. Each module has one graded lab, and the section ends with a capstone lab and a knowledge check.

## Modules

**Mutual TLS Between Workloads**

- Explain sidecar injection.
- Describe workload identity and certificates.
- Name the PeerAuthentication modes and scopes.
- Verify strict mode with two clients.

**Authorizing Workload Identity**

- Write an AuthorizationPolicy.
- Explain ALLOW and DENY evaluation order.
- Name callers by principal.
- Find the cause of a denial.

## Labs and quiz

The labs are marked UNTESTED: they passed static checks and have not been run. The capstone lab combines the skills of the section. The quiz has single-choice questions and a pass score of 70 percent.
