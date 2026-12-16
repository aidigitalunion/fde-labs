-- Who is (not) using it? Adoption and acceptance by shift, last 4 weeks (after the training in week 4).
SELECT shift,
       count(*) AS work_orders,
       round(avg(CASE WHEN mode = 'assisted' THEN 1 ELSE 0 END), 3) AS adoption_rate,
       round(avg(CASE WHEN outcome = 'rejected' THEN 1 ELSE 0 END) FILTER (WHERE mode = 'assisted'), 3) AS rejection_rate,
       count(DISTINCT user_id) AS users
FROM wo
WHERE week >= 5
GROUP BY shift
ORDER BY adoption_rate;
