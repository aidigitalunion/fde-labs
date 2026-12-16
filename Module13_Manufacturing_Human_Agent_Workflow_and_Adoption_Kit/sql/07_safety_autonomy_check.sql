-- Governance check: safety-related work orders must NEVER be handled above autonomy level L1 (human decides).
SELECT autonomy_level, safety_related, count(*) AS n
FROM wo
GROUP BY ALL
ORDER BY autonomy_level, safety_related;
