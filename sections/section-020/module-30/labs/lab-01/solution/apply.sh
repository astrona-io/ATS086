#!/usr/bin/env bash
# Reference solution. Run only by `astrona test`.
set -euo pipefail
helm repo add cilium https://helm.cilium.io
helm upgrade cilium cilium/cilium --version 1.20.2 --namespace kube-system --reuse-values --set encryption.enabled=true --set encryption.type=wireguard --set encryption.strictMode.enabled=true --set encryption.strictMode.cidr=10.244.0.0/16 --set encryption.strictMode.allowRemoteNodeIdentities=true --wait --timeout 300s
kubectl -n kube-system rollout restart daemonset/cilium
kubectl -n kube-system rollout status daemonset/cilium --timeout=300s
sleep 10
