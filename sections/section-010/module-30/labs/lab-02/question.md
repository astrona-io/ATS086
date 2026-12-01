# Lock Down A Namespace With A Clusterwide Deny Policy

The security team wants one cluster-wide rule for namespace `starfleet-086-010-03-02`: no traffic from namespace `outpost-086-010-03-02` may enter it, and no pod in it may connect to addresses outside the cluster. Traffic inside the cluster must keep working.

Create a CiliumClusterwideNetworkPolicy named `starfleet-lockdown` that:

1. selects every pod in `starfleet-086-010-03-02` and no pod in any other namespace, and has `ingress`, `ingressDeny`, `egress` and `egressDeny` sections;
2. denies ingress from every pod in `outpost-086-010-03-02` with an `ingressDeny` rule, so pod `drifter` times out to the Service `probe`;
3. allows ingress from the `cluster` entity, so pod `shuttle` still gets HTTP 200 from the Service `probe`;
4. denies egress to the `world` entity with an `egressDeny` rule and allows egress to every other destination, so `shuttle` times out to `http://1.1.1.1/`.

Do not create any other policy. `drifter` must still reach the Kubernetes API server.
