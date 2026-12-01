# Find And Fix A Broken NetworkPolicy

In namespace `starfleet-086-010-04-01`, pod `shuttle` can no longer reach the Service `probe` on TCP port 9898. An administrator applied two NetworkPolicy objects, and the allow policy has more than one fault.

Fix the NetworkPolicy `allow-shuttle-to-probe` in `starfleet-086-010-04-01` so that:

1. it selects the `probe` pods for ingress and admits only pods labelled `app: shuttle` on TCP port 9898;
2. `shuttle` gets HTTP 200 from the Service `probe`;
3. pod `drifter` in namespace `outpost-086-010-04-01` still times out to `probe`;
4. `default-deny-ingress` stays as it is.

Keep the name `allow-shuttle-to-probe`. Do not create or delete any other policy.
