-- Select policy by purchase date. The baseline pins the earliest revision.
order_revision AS (
  SELECT o.order_id, {revision_selection} AS policy_date
  FROM orders AS o
  JOIN refund_windows AS w
    ON w.tier_code = o.tier_code AND w.effective_date <= o.order_date
  GROUP BY o.order_id
),
order_policy AS (
  SELECT
    o.order_id,
    o.order_date,
    w.window_days,
    w.effective_date AS policy_date,
    CASE
      WHEN o.fulfilled = 1 AND o.order_date <= {cutoff} THEN o.gross_cents
      ELSE 0
    END AS recognized_cents
  FROM orders AS o
  JOIN order_revision AS revision ON revision.order_id = o.order_id
  JOIN refund_windows AS w
    ON w.tier_code = o.tier_code AND w.effective_date = revision.policy_date
),
refund_totals AS (
  SELECT
    p.order_id,
    p.policy_date,
    p.recognized_cents,
    COALESCE(SUM(r.amount_cents), 0) AS eligible_refunds
  FROM order_policy AS p
  LEFT JOIN refunds AS r
    ON r.order_id = p.order_id
    AND r.settled = 1
    AND r.posted_date BETWEEN p.order_date AND p.order_date + p.window_days
    AND r.posted_date <= {cutoff}
  GROUP BY p.order_id, p.policy_date, p.recognized_cents
),
recognized_refunds AS (
  SELECT
    order_id,
    policy_date,
    recognized_cents,
    CASE
      WHEN eligible_refunds > recognized_cents THEN recognized_cents
      ELSE eligible_refunds
    END AS refund_cents
  FROM refund_totals
)
SELECT
  order_id,
  policy_date,
  CASE WHEN recognized_cents > 0 THEN 1 ELSE 0 END AS recognized,
  refund_cents,
  recognized_cents - refund_cents AS net_cents
FROM recognized_refunds
ORDER BY order_id;
