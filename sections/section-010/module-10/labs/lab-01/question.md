# Isolate A Namespace With Default Deny

In namespace `starfleet-086-010-01-01`, every pod accepts connections from everywhere. Only pod `shuttle` may reach the `probe` pods (label `app: probe`, TCP port 9898).

In `starfleet-086-010-01-01`:

1. create a NetworkPolicy named `default-deny-ingress` that selects every pod, isolates ingress and has no rules, so nothing reaches the `ledger` pods;
2. create a NetworkPolicy named `allow-shuttle-to-probe` that selects the `probe` pods for ingress, so `shuttle` reaches the Service `probe`;
3. make sure pod `drifter` in namespace `outpost-086-010-01-01` can no longer reach `probe`;
4. limit the allow rule to pods labelled `app: shuttle` in `starfleet-086-010-01-01`, on TCP port 9898 only.

Do not create any NetworkPolicy in `outpost-086-010-01-01`.
