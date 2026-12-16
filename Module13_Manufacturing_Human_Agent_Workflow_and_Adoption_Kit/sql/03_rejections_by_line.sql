-- Where does the agent fail? Rejection rate by production line, with the most common reason.
WITH r AS (
  SELECT line, reject_reason, count(*) AS n,
         row_number() OVER (PARTITION BY line ORDER BY count(*) DESC) AS rk
  FROM wo WHERE outcome = 'rejected' GROUP BY line, reject_reason
)
SELECT w.line,
       count(*) FILTER (WHERE mode = 'assisted') AS drafts,
       round(avg(CASE WHEN outcome = 'rejected' THEN 1 ELSE 0 END) FILTER (WHERE mode = 'assisted'), 3) AS rejection_rate,
       any_value(r.reject_reason) AS top_reason,
       any_value(r.n) AS top_reason_count
FROM wo w LEFT JOIN r ON r.line = w.line AND r.rk = 1
GROUP BY w.line
ORDER BY rejection_rate DESC;
