# Observing And Troubleshooting Policy (Playground)

- **Slug:** ats-086-playground-010-04
- **Type:** Astrona playground. A clean environment with no task and no grading. Checked by reading, not tested.

The namespace `starfleet` has a `probe` Service, a `shuttle` client and no policy. The namespace `outpost` has a `drifter` client. Hubble is enabled in the agents, and Hubble Relay and Hubble UI run in `kube-system`. The Hubble UI opens as a browser tab.

## Run it

```sh
astrona run -c sections/section-010/module-40/playground
astrona destroy ats-086-playground-010-04
```
