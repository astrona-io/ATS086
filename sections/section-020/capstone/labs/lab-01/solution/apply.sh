#!/usr/bin/env bash
# Reference solution. Run only by `astrona test`.
set -euo pipefail
helm repo add cilium https://helm.cilium.io
helm upgrade cilium cilium/cilium --version 1.20.2 --namespace kube-system --reuse-values --set encryption.enabled=true --set encryption.type=wireguard --set encryption.nodeEncryption=true --wait --timeout 300s
kubectl -n kube-system rollout restart daemonset/cilium
kubectl -n kube-system rollout status daemonset/cilium --timeout=300s
sleep 10
