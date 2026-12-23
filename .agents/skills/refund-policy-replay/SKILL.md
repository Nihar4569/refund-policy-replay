---
name: refund-policy-replay
description: Replay versioned refund windows against order and refund fixtures to catch order-level revenue regressions after a policy or tier-code change. Use when validating a revised refund definition before a catalog rollout or investigating a mismatch in this repository.
---

# Refund Policy Replay

1. Locate the repository root and read `docs/refund-policy.md`. Compare the effective dates, tier codes and day counts in `fixtures/refund_windows.csv` with the approved policy. Retain the source document or context-set reference when evaluating another policy.
2. Run `python3 replay.py --json` from the root. Report both runs, the number of mismatched orders and the total net revenue in cents. An exit code of `1` means the grounded query disagreed with the independent expectations. An exit code of `2` directs you to an input or query error.
3. For a failed order, read its purchase date and tier, the applicable policy revision and the eligible posting dates before editing SQL. Use the purchase date to select the revision and the report date to cut off orders and postings. Calculate expected amounts independently before editing `expected.csv`.
4. For a policy change, include at least one case on each side of the effective date and at the last eligible day and the day after. Re-run the full fixture. Report which orders changed and whether the net difference hides offsetting errors.

To inspect the portable statement, run `python3 replay.py --emit-sql grounded`. Use an existing BigQuery sandbox when asked for a cloud replay. The local replay is sufficient for checking the fixture and requires no credentials.
