# Welcome To The Course

Welcome, and thank you for joining. This course is about one question: how do you make sure that only the right traffic moves through a Kubernetes cluster, and that nobody can read or fake it on the way? You will build, break and fix real clusters on your own machine. At the end, you will know what each network security setting does and why it matters.

This page tells you who the course is for, what you will be able to do, and how the course works. Read it once before you start. It takes about five minutes.

## Who this course is for

This course is for people who already run Kubernetes and now want to secure its network. You should be able to create a pod, a Deployment and a Service with `kubectl`, and read a YAML file without help. The course explains every network and security term the first time it appears.

Many readers prepare for the Certified Kubernetes Network Engineer (CKNE) exam. The CKNE is a hands-on exam from the Cloud Native Computing Foundation (CNCF) and the Linux Foundation. You solve tasks on live clusters within two hours, in a Linux desktop with a terminal and web-based tools. This course covers the Network Security and Policy domain of that exam, which is worth 25% of the score. If you do not plan to take the exam, the course still teaches skills you can use at work every day.

## What you will be able to do

The course follows the official Network Security and Policy objectives. When you finish, you will be able to:

- Write NetworkPolicy and Cilium network policies that allow only the traffic a pod needs, and find the policy that drops a flow with Hubble.
- Encrypt the traffic between pods and between nodes with WireGuard or IPsec, and prove on the wire that it is encrypted.
- Serve HTTPS from a Gateway with certificates that cert-manager issues and renews, and secure the connection from the Gateway to the backend.
- Give every workload a cryptographic identity, require mutual TLS between pods, and allow or deny requests by identity, path and token.

Each of these is a section of the course, and the sections come in this order.

## Words you will see

A few words come back on almost every page. The course uses the real terms, because these are the words you meet in the documentation, in the logs and in the exam.

- **Cluster:** a group of machines that run Kubernetes together.
- **Node:** one machine in the cluster. The control plane node runs the cluster's management parts; a worker node runs your pods.
- **Namespace:** a named group of objects inside a cluster. Many network rules apply to one namespace at a time.
- **CNI plugin:** the Container Network Interface plugin, the component that gives each pod its network and, in this course, also enforces network policies and encryption. The course uses Cilium.
- **Transport Layer Security (TLS):** the protocol that encrypts a connection and proves the identity of the server, and with mutual TLS (mTLS) also of the client.
- **Manifest:** a YAML file that describes a Kubernetes object you want to create.

Each module defines the other terms it needs, such as Gateway, certificate or AuthorizationPolicy, when they first appear.

## The example application

Every example and lab uses the same small application, so you can focus on the security setting and not on a new app each time. The workloads have short names: `bridge`, `scout`, `shuttle`, `probe` and `drifter`. Most of them run in a namespace called `starfleet`, and a second namespace called `outpost` plays the role of another team or an untrusted client.

The names have no technical meaning. They are just easy to tell apart in a command or a log line. In a lab, the namespace names get a number at the end, for example `starfleet-086-010-01-01`, so that each lab has its own namespaces and labs never get in each other's way.

## How the course is laid out

The course has one section for each objective. Each section starts with a short introduction and a list of what you will learn in it. A section then has several modules, and each module covers one topic. A capstone lab at the end of each section combines the skills of its modules in one task.

A module has four kinds of pages. The landing page lists the goals, what you should know first and the order of the parts. The parts do the real teaching, one idea per part. A graded lab comes right after the part it practises. The summary page closes the module and repeats the key ideas, and a short knowledge check follows it.

Each module comes with a playground. A playground is a private, ungraded practice environment that runs on your machine. You use it to follow the hands-on steps in the parts. Labs run in their own separate environment, so you can try things in the playground without any risk to your lab score.

The playgrounds and labs use kind (Kubernetes in Docker), a tool that runs each Kubernetes node as a container. Every cluster has two nodes, so you can see traffic that crosses from one node to the other. Some environments also open a web tool, such as the Hubble UI, in a browser tab of the workspace.

## How to read a page

Each part reads like a short chapter of a book. It opens with the problem it solves, explains how the system works, and then shows it on the playground. You run each command yourself and compare your output with the output on the page. Allow about 15 minutes per part, including the hands-on steps.

Each part ends with a "Common pitfalls" box. It lists the mistakes people make most often with that topic. Read it carefully, because many exam tasks test exactly these details.

When you reach a lab, try to solve the task on your own first. The task tells you what the result must look like, and the platform checks your cluster when you submit. Open the solution only when you are done or truly stuck. You learn the most when you find the answer yourself.

Ready? The next page shows you how to set up your machine for the course.
