# Refund Policy Replay

A Skill Ville Season 17 extension of [Agent-Ready Data Prep](https://github.com/AbiramiSukumaran/project-02-knowledge-catalog-semantics). The original lab uses Google Cloud Knowledge Catalog to ground a revenue query in business definitions. This project adds a release check for the next policy change. It runs the same order and refund history against a stale policy and the policy in force at purchase, then checks each order against independently specified expectations.

The [Skill Ville lab write-up](docs/skill-ville-lab.md) records the full Knowledge Catalog run and how to reproduce the extension. The [technical article](https://sites.google.com/view/nihar-sahu-skill-ville/home) includes the BigQuery Sandbox query and observed results.

## Run the replay

With Python 3.9 or later, from the repository root:

```sh
python3 replay.py
python3 replay.py --json
```

The bundled dataset is synthetic. The replay runs in memory with SQLite and uses the Python standard library. The command exits `1` if any grounded result differs from its expected result, and `2` for a malformed fixture or a query error. The stale-policy run is a comparison and does not affect the exit code.

| Run | Orders with unexpected results | Net revenue |
| --- | ---: | ---: |
| Earliest policy for every order | 3 of 12 | $682.00 |
| Policy in force at purchase | 0 of 12 | $667.00 |

The stale rules overstate total net revenue by **$15.00**, even though the individual mistakes total **$75.00** in absolute value. The replay identifies orders 102, 103 and 109. Order 102 loses a valid $45.00 refund under the stale rule. Orders 103 and 109 get $22.00 and $8.00 in refunds beyond the actual window. Checking only the aggregate would hide how the errors offset each other.

## Policy and data

The synthetic policy uses the original lab’s January tier windows as a starting point. The VIP and Standard codes switch meanings beginning July 1. This fixture models recognized order revenue after settled refunds, with its own [business rules](docs/refund-policy.md).

1. [`fixtures/refund_windows.csv`](fixtures/refund_windows.csv) captures the effective date and allowed number of calendar days for each tier code.
2. [`replay.sql`](replay.sql) selects a revision using the order date, applies the refund window and report cutoff, and caps the recognized refund at the order value.
3. [`fixtures/expected.csv`](fixtures/expected.csv) is the order-level reference. It includes boundary dates, partial refunds, cancelled orders, pending refunds, future events and an order without any refunds.

To check another revision, add the effective date and tier windows, create orders on both sides of the change, and calculate the expected rows from the business policy independently of the query. Keep exactly one expected row per order. Supply a separate directory with the same CSV headers using `--fixtures DIR`. Dates use `YYYY-MM-DD`, flags use `0` or `1`, and all amounts use whole cents. Each refund row represents one distinct posting. The sample report date is August 1, 2026 and is defined in `replay.py`.

## Try the same query in BigQuery

The [sandbox comparison query](sql/bigquery_comparison.sql) returns both versions side by side for all 12 orders. Paste it into BigQuery Studio in a [BigQuery sandbox project](https://docs.cloud.google.com/bigquery/docs/sandbox). The verified job processed zero bytes and used only inline synthetic data.

Generate either replay for a different fixture directory with the same CSV headers:

```sh
python3 replay.py --emit-sql grounded
python3 replay.py --emit-sql baseline
```

Both statements use a read-only `SELECT` and work without uploaded tables or a billing account in the sandbox. The `policy_date` output is a Python date ordinal and the local JSON output renders it as an ISO date.

For a catalog-backed rollout, populate the policy fixture from a reviewed definition in the context set and retain the policy reference with the release decision. This repo keeps the source definition and both revisions in Git for local and sandbox replay.

## Agent Skill

The included [Refund Policy Replay skill](.agents/skills/refund-policy-replay/SKILL.md) explains how to check a policy revision, diagnose a failed order and prepare evidence for review. Open this repository in a compatible coding workspace and ask it to replay the refund policy fixtures.

## Run the regression tests

```sh
python3 -m unittest discover -s tests -v
```

The tests check the known stale-policy failures, the grounded runner's failure status when a rule is wrong, and agreement between the example BigQuery query and the local runner.
