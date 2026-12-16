-- Adoption funnel by week: share of work orders created with the agent, and what happened to the drafts.
SELECT week,
       count(*)                                                   AS work_orders,
       round(avg(CASE WHEN mode = 'assisted' THEN 1 ELSE 0 END), 3) AS adoption_rate,
       round(avg(CASE WHEN outcome = 'approved' THEN 1 ELSE 0 END) FILTER (WHERE mode = 'assisted'), 3) AS approved_as_is,
       round(avg(CASE WHEN outcome = 'edited'   THEN 1 ELSE 0 END) FILTER (WHERE mode = 'assisted'), 3) AS edited,
       round(avg(CASE WHEN outcome = 'rejected' THEN 1 ELSE 0 END) FILTER (WHERE mode = 'assisted'), 3) AS rejected,
       count(DISTINCT user_id) FILTER (WHERE mode = 'assisted')   AS active_users
FROM wo
GROUP BY week
ORDER BY week;
