# Find A Dropped Flow With Hubble

In namespace `starfleet-086-010-04-02`, one of the client pods reports that its requests to the Service `probe` on TCP port 9898 time out. It should be allowed.

1. Use Hubble to find which client in `starfleet-086-010-04-02` has its requests to `probe` dropped by policy.
2. Create a ConfigMap named `hubble-findings` in `starfleet-086-010-04-02` with two keys:
   - `dropped-source`: the name of that client pod;
   - `drop-flow`: one dropped flow from that client to a `probe` pod, as `hubble observe -o json` prints it.
3. Change the CiliumNetworkPolicy `probe-ingress` so that this client and `shuttle` get HTTP 200 from `probe`, while pod `drifter` in namespace `outpost-086-010-04-02` still times out.

Admit the clients by their labels. Do not create any other policy.
