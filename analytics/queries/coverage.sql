-- Single-snapshot repositories are included so missing growth history remains visible.
SELECT r.full_name, COALESCE(r.language, 'Unclassified') AS primary_language,
       r.is_fork, r.archived, COUNT(*) AS snapshot_count,
       MIN(s.collected_on) AS first_observed, MAX(s.collected_on) AS last_observed
FROM repositories r JOIN snapshots s ON r.id = s.repository_id
GROUP BY r.id, r.full_name, r.language, r.is_fork, r.archived
ORDER BY r.full_name;
