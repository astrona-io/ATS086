# Edge Cases And Cluster-Wide Policies (Playground)

- **Slug:** ats-086-playground-010-05
- **Type:** Astrona playground. A clean environment with no task and no grading. Checked by reading, not tested.

The namespace `starfleet` has the `probe` and `ledger` pods with three named ports each and a `shuttle` client. The namespace `outpost` has a `drifter` client. No policy exists.

## Run it

```sh
astrona run -c sections/section-010/module-50/playground
astrona destroy ats-086-playground-010-05
```
