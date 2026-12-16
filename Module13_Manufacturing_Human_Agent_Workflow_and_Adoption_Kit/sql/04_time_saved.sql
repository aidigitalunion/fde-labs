-- Value: minutes per work order by outcome, and hours saved by agent-assisted work orders vs the manual median.
WITH m AS (SELECT median(minutes_spent) AS manual_median FROM wo WHERE mode = 'manual')
SELECT outcome,
       count(*) AS n,
       round(median(minutes_spent), 1) AS median_minutes,
       CASE WHEN outcome = 'manual' THEN NULL ELSE round(sum(m.manual_median - minutes_spent) / 60, 1) END AS hours_saved_vs_manual
FROM wo, m
GROUP BY outcome
ORDER BY n DESC;
