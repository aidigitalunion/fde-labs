-- What do people say? Join the pulse survey with behaviour.
SELECT s.shift,
       round(avg(s.trust_1to5), 2) AS avg_trust,
       round(avg(s.ease_1to5), 2)  AS avg_ease,
       round(avg(CASE WHEN s.attended_training = 'yes' THEN 1 ELSE 0 END), 2) AS trained_share,
       string_agg(DISTINCT s.comment, ' | ') AS comments
FROM survey s
GROUP BY s.shift
ORDER BY avg_trust;
