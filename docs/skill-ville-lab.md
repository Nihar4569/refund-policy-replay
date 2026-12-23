# From policy grounding to a regression test

Skill Ville Season 17 · Project 2, Agent-Ready Data Prep · December 23, 2026

[Refund Policy Replay on GitHub](https://github.com/Nihar4569/refund-policy-replay) adds an order-level regression check to [the original Knowledge Catalog lab](https://github.com/AbiramiSukumaran/project-02-knowledge-catalog-semantics). The lab supplies an approved definition for one analysis. The extension treats a revision to that definition as a change that can be tested against historical orders before release.

## What ran in Google Cloud

The Skill Ville event-credit project loaded 5,000 synthetic customers, 29,300 orders, 2,493 support tickets and 43,614 web events from AuraRetail. BigQuery exposed two policy PDFs through a Cloud Storage object table. Two Data Profile jobs and the order Data Quality job finished successfully. The business glossary contained four reviewed terms, and the Open Knowledge Format preview showed nine creates and no updates or deletes. The nine entries were verified in the published context set.

Gemini extracted the policy's VIP tier code, 180-day tenure requirement, escalation or customer-satisfaction threshold, excluded category, clean-order flag and 30-day window from the refund PDF. The Knowledge Catalog LookupContext API returned schema context. Remote MCP listed its live tools and returned the AuraRetail business glossary through an authenticated `get_glossary` request.

| Upstream Q3 comparison | Customers | Orders | Revenue |
| --- | ---: | ---: | ---: |
| Ungrounded query | 1,473 | 3,545 | $605,831.91 |
| Policy-grounded query | 35 | 58 | $17,653.70 |

The grounded query answers a narrower business question. It includes eligible Enterprise VIP customers, clean positive orders and the policy's category exclusion.

## Try the extension

1. Clone this repository and run `python3 replay.py` from its root. The [synthetic policy](refund-policy.md) switches the VIP and Standard codes on July 1. Each order retains its purchase-date rules.
2. Compare the stale and grounded order results. The stale rule diverges on orders 102, 103 and 109. Their errors total $75.00 in absolute value, though the total revenue differs by $15.00.
3. Run `python3 -m unittest discover -s tests -v`. One test changes the current VIP window and confirms that the release check fails. Another checks that the two local runs agree with the standalone SQL example.
4. Optionally paste [the same comparison](../sql/bigquery_comparison.sql) into BigQuery Sandbox. The verified query returned all 12 orders and processed zero bytes. The [Agent Skill](../.agents/skills/refund-policy-replay/SKILL.md) guides repeatable checks for the next policy revision.

## Reproducing the source lab

- If BigQuery rejects the seed script's final count, use `row_count` as the alias. The original `rows` alias is a reserved keyword.
- Wait for the glossary creation operation to finish before creating children. An immediate category request can return `404` while its parent provisions.
- Include the protocol version and client capabilities in the MCP request's `_meta` object as well as the transport headers. The headers-only request returned HTTP `400`. [Knowledge Catalog MCP documentation](https://docs.cloud.google.com/knowledge-catalog/docs/use-remote-mcp)
- The notebook references the retired `gemini-2.5-flash` endpoint. The PDF extraction succeeded with `gemini-3.5-flash-lite`. [Google Cloud model lifecycle](https://docs.cloud.google.com/gemini/platform/models/model-versions)
