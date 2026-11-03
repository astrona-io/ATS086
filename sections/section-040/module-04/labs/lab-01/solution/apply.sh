#!/usr/bin/env bash
# Reference solution. Run only by `astrona test`.
set -euo pipefail
jwks="$(kubectl -n starfleet get configmap jwt-demo -o jsonpath='{.data.jwks}')"
kubectl apply -f - <<Y
apiVersion: security.istio.io/v1
kind: RequestAuthentication
metadata:
  name: probe-jwt
  namespace: starfleet
spec:
  selector:
    matchLabels:
      app: probe
  jwtRules:
  - issuer: testing@starfleet.example
    jwks: '${jwks}'
---
apiVersion: security.istio.io/v1
kind: AuthorizationPolicy
metadata:
  name: probe-require-jwt
  namespace: starfleet
spec:
  selector:
    matchLabels:
      app: probe
  action: ALLOW
  rules:
  - from:
    - source:
        requestPrincipals:
        - "*"
Y
sleep 12
