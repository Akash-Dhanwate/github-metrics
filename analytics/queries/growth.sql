-- Latest interval per non-fork repository. Compare rates when collection intervals differ.
WITH intervals AS (
    SELECT repository_id, collected_on, stars,
           LAG(stars) OVER (PARTITION BY repository_id ORDER BY collected_on) AS previous_stars,
           LAG(collected_on) OVER (PARTITION BY repository_id ORDER BY collected_on) AS previous_date,
           ROW_NUMBER() OVER (PARTITION BY repository_id ORDER BY collected_on DESC) AS recency
    FROM snapshots
)
SELECT r.full_name, r.language, r.archived, i.previous_date, i.collected_on,
       i.previous_stars, i.stars,
       i.stars - i.previous_stars AS net_star_change,
       ROUND(julianday(i.collected_on) - julianday(i.previous_date), 2) AS interval_days,
       ROUND((i.stars - i.previous_stars) / NULLIF(julianday(i.collected_on) - julianday(i.previous_date), 0), 2) AS net_stars_per_day,
       ROUND(100.0 * (i.stars - i.previous_stars) / NULLIF(i.previous_stars, 0), 2) AS percent_change
FROM intervals i JOIN repositories r ON r.id = i.repository_id
WHERE i.recency = 1 AND i.previous_date IS NOT NULL AND r.is_fork = 0
ORDER BY net_stars_per_day DESC, r.full_name;
