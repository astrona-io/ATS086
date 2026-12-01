# Allow One HTTP Path With CiliumNetworkPolicy

In namespace `starfleet-086-010-03-01`, the `probe` pods (label `app: probe`, TCP port 9898) must answer only health checks, and only from pod `shuttle`.

Create a CiliumNetworkPolicy named `probe-l7` in `starfleet-086-010-03-01` that:

1. selects the `probe` pods and allows ingress only from pods labelled `app: shuttle`, on TCP port 9898, with an HTTP rule for method `GET` and path `/healthz`;
2. lets `shuttle` get HTTP 200 from `GET /healthz` on the Service `probe`;
3. makes every other request from `shuttle`, such as `GET /version` or `POST /healthz`, get HTTP 403;
4. blocks pod `drifter` in namespace `outpost-086-010-03-01` from `probe`.

Use the `CiliumNetworkPolicy` kind. Do not create any other policy.
