# Reproducible repository growth analysis

Question: within a declared cohort, which repositories gained stars fastest between observations, and how does that differ from ranking by total stars?

The bundled dataset is **synthetic test data**, not evidence about real projects. Use it to reproduce the calculations offline with Python 3.11+ and no extra dependencies:

```sh
python -m analytics.pipeline --db /tmp/github-metrics-demo.sqlite import analytics/data/demo.json
python -m analytics.pipeline --db /tmp/github-metrics-demo.sqlite report --output /tmp/github-metrics-reports
```

Expected findings: alpha gains 14 stars (2/day), beta gains 7 (1/day), and new gains 7 (1/day). Beta remains more popular by total stars. The fork is excluded from growth comparisons. Archived loses 2 stars; negative changes are retained. Percentage growth from a zero baseline is NULL, not infinity. A repeated import updates the same repository/date pair instead of duplicating it.

To collect a real cohort, install backend dependencies, declare the usernames, and repeat on separate UTC dates:

```sh
python -m analytics.pipeline --db metrics.sqlite collect octocat torvalds
python -m analytics.pipeline --db metrics.sqlite report --output reports
```

Write down why you chose the cohort **before** interpreting rankings. Do not mix synthetic rows into the real collection database. Collection is explicit: there is no scheduled job or background database write in the web application.

## Data dictionary

- `repositories.id`: stable GitHub repository identifier, used across renames.
- `full_name`, `language`, `is_fork`, `archived`: latest imported metadata. Historical cohort membership is not reconstructed.
- `snapshots.repository_id`, `collected_on`: unique repository/UTC-date pair. A rerun replaces that day's observation.
- `stars`, `forks`: nonnegative public counters at observation time.
- `open_issues_and_prs`: GitHub's combined open issues and pull requests counter.
- `net_stars_per_day`: latest counter difference divided by elapsed calendar days, not the number of star events.
- `percent_change`: counter difference / previous stars × 100; undefined for a zero baseline.

## Limitations

This is descriptive analysis, not causal inference or a developer hiring score. Selection bias, repository age, topic, external publicity, and survival bias affect comparisons. Deleted/private repositories are not captured. Collection dates can be irregular; rates are interval averages. Metadata is latest-known; archive/language changes are not historical dimensions. Daily collection is not atomic. At least two observations are necessary for growth, and the coverage report includes repositories that lack them. SQL uses latest observed intervals, which can cover different periods across repositories; inspect the dates before comparing.
