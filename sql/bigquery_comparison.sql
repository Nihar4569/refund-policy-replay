-- Skill Ville sample comparison verified in BigQuery Sandbox.
-- Dates use Python ordinals. The reporting cutoff is August 1, 2026.
WITH orders AS (
SELECT 101 AS order_id, 739797 AS order_day, 1 AS tier, 1 AS fulfilled, 10000 AS gross_cents
UNION ALL SELECT 102,739798,3,1,15000
UNION ALL SELECT 103,739798,1,1,10000
UNION ALL SELECT 104,739798,2,1,12000
UNION ALL SELECT 105,739800,3,1,5000
UNION ALL SELECT 106,739800,2,0,10000
UNION ALL SELECT 107,739800,2,1,8000
UNION ALL SELECT 108,739822,3,1,6000
UNION ALL SELECT 109,739807,1,1,12500
UNION ALL SELECT 110,739807,1,1,6400
UNION ALL SELECT 111,739833,2,1,7000
UNION ALL SELECT 112,739768,3,1,4000
), refunds AS (
SELECT 101 AS order_id, 739827 AS posted_day, 1 AS settled, 3000 AS amount_cents
UNION ALL SELECT 101,739828,1,2500
UNION ALL SELECT 102,739828,1,4500
UNION ALL SELECT 103,739818,1,2200
UNION ALL SELECT 104,739819,1,4500
UNION ALL SELECT 104,739801,0,1000
UNION ALL SELECT 105,739801,1,3000
UNION ALL SELECT 105,739802,1,3000
UNION ALL SELECT 106,739807,1,3000
UNION ALL SELECT 107,739799,1,1000
UNION ALL SELECT 107,739800,1,1000
UNION ALL SELECT 108,739830,1,2000
UNION ALL SELECT 108,739828,1,1000
UNION ALL SELECT 109,739821,1,2200
UNION ALL SELECT 109,739822,1,800
UNION ALL SELECT 112,739782,1,1000
UNION ALL SELECT 112,739783,1,600
), windows AS (
SELECT 739617 AS effective_day, 1 AS tier, 30 AS window_days
UNION ALL SELECT 739617,2,21
UNION ALL SELECT 739617,3,14
UNION ALL SELECT 739798,1,14
UNION ALL SELECT 739798,2,21
UNION ALL SELECT 739798,3,30
), revisions AS (
SELECT o.order_id, MIN(w.effective_day) AS stale_day,
MAX(w.effective_day) AS grounded_day
FROM orders o JOIN windows w ON w.tier = o.tier AND w.effective_day <= o.order_day
GROUP BY o.order_id
), policies AS (
SELECT order_id, 'stale' AS mode, stale_day AS effective_day FROM revisions
UNION ALL SELECT order_id, 'grounded', grounded_day FROM revisions
), decisions AS (
SELECT p.mode, o.order_id,
CASE WHEN o.fulfilled = 1 AND o.order_day <= 739829 THEN o.gross_cents ELSE 0 END AS recognized_cents,
COALESCE(SUM(r.amount_cents), 0) AS eligible_cents
FROM policies p
JOIN orders o USING (order_id)
JOIN windows w ON w.tier = o.tier AND w.effective_day = p.effective_day
LEFT JOIN refunds r ON r.order_id = o.order_id
AND r.settled = 1
AND r.posted_day BETWEEN o.order_day AND o.order_day + w.window_days
AND r.posted_day <= 739829
GROUP BY 1, 2, 3
), net AS (
SELECT mode, order_id,
recognized_cents - LEAST(recognized_cents, eligible_cents) AS net_cents
FROM decisions
)
SELECT order_id,
MAX(CASE WHEN mode = 'stale' THEN net_cents END) AS stale_net_cents,
MAX(CASE WHEN mode = 'grounded' THEN net_cents END) AS grounded_net_cents
FROM net
GROUP BY order_id
ORDER BY order_id;
