-- Individual adoption: candidates for champions (high adoption, low rejection) and people who need support.
SELECT user_id, shift, role,
       count(*) AS work_orders,
       round(avg(CASE WHEN mode = 'assisted' THEN 1 ELSE 0 END), 2) AS adoption_rate,
       round(avg(CASE WHEN outcome = 'rejected' THEN 1 ELSE 0 END) FILTER (WHERE mode = 'assisted'), 2) AS rejection_rate
FROM wo
GROUP BY ALL
HAVING count(*) >= 10
ORDER BY adoption_rate DESC;
