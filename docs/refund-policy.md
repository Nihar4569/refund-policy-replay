# Synthetic refund policy

This policy covers the fixture ledger through **August 1, 2026**, inclusive. It uses integer cents and calendar dates. A fulfilled order is recognized at gross order value on its order date. Cancelled orders and orders dated after the report cutoff contribute zero revenue and zero recognized refunds.

| Effective date | Tier code 1 | Tier code 2 | Tier code 3 |
| --- | --- | --- | --- |
| January 1, 2026 | VIP, 30 days | Gold, 21 days | Standard, 14 days |
| July 1, 2026 | Standard, 14 days | Gold, 21 days | VIP, 30 days |

Orders retain the tier mapping and window effective on the date of purchase. A settled refund qualifies if its posting date falls between the order date and the last day of the window, including both endpoints, and is on or before the report cutoff. Multiple qualifying postings can reduce order revenue to zero. Their recognized sum is capped at the gross order amount.

## Expected order results

| Order | Evidence for the expected result |
| --- | --- |
| 101 | The June 30 purchase retains the 30-day window. The July 30 posting counts and the July 31 posting falls outside it. |
| 102 | Tier 3 becomes VIP on July 1. The 30th-day refund qualifies. |
| 103 | Tier 1 becomes Standard on July 1. The 20th-day refund falls outside its window. |
| 104 | The Gold window includes day 21. The pending posting contributes zero. |
| 105 | Two settled refunds total $60 against a $50 purchase. Recognized refunds are $50. |
| 106 | The order is cancelled, so both recognized revenue and refunds are zero. |
| 107 | The posting on the purchase date qualifies. The earlier posting falls outside the window. |
| 108 | The July 31 refund qualifies. The August 2 posting occurs after the August 1 cutoff. |
| 109 | The day-14 refund qualifies. The day-15 refund falls outside the Standard window. |
| 110 | There are no refund postings. Net revenue equals gross. |
| 111 | The order occurs after the reporting cutoff and contributes zero. |
| 112 | Tier 3 still meant Standard in June. Day 14 qualifies and day 15 falls outside the window. |
