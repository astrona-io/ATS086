# Allow One Pod From One Namespace

The `probe` pods (label `app: probe`, TCP port 9898) in namespace `starfleet-086-010-02-02` accept connections from everywhere. Only auditors from namespace `outpost-086-010-02-02` may reach them. The namespaces `outpost-086-010-02-02` and `relay-086-010-02-02` both carry the label `zone: frontier`, and both run a pod labelled `role: auditor`.

In `starfleet-086-010-02-02`, create a NetworkPolicy named `probe-from-auditors` that selects the `probe` pods for ingress and:

1. allows TCP 9898 only from pods labelled `role: auditor` in a namespace selected by its name `outpost-086-010-02-02`, with both selectors in one `from` item;
2. lets pod `auditor` in `outpost-086-010-02-02` reach the Service `probe`;
3. blocks pod `drifter` in `outpost-086-010-02-02`;
4. blocks pod `wayfarer` in `relay-086-010-02-02`, although it is labelled `role: auditor`.

Do not create any NetworkPolicy in `outpost-086-010-02-02` or `relay-086-010-02-02`, and do not change any labels.
