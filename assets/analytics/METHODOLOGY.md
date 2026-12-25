# GitHub Mission Control — Data Methodology

All statistics in `assets/analytics/github_data.json` are collected from the official GitHub GraphQL API (`https://api.github.com/graphql`) for `Aryankashyapnit`.

## Metric Definitions

- **Repository Scope**: All non-fork public repositories owned by `Aryankashyapnit` (`25` repositories at last fetch).
- **Total Stars**: Sum of `stargazerCount` across all non-fork public repositories.
- **Total Contributions**: Official `contributionsCollection.contributionCalendar.totalContributions` for the trailing 365-day window (`2025-12-21` to `2026-12-25`).
- **Current & Longest Streak**: Calculated chronologically from `contributionDays` where `contributionCount > 0`. Current streak allows today to be `0` if contributions are still pending for the current UTC day.
- **Language Distribution**: Sum of measured language bytes across all non-fork public repositories. Percentages reflect codebase byte share, **not** skill proficiency.
- **3D Contribution City**: Each isometric column height is linearly scaled from `0` (flat pad) to `92px` (`max_daily` contributions) using the real 365-day calendar.

## Automation

- `.github/workflows/snake.yml` (`Platane/snk/svg-only@v3`)
- `.github/workflows/update-analytics.yml` (runs `fetch_github_data.py`, `generate_analytics.py`, `generate_contribution_city.py`)
- `.github/workflows/pacman.yml` (`abozanona/pacman-contribution-graph@main`)

All workflows publish to the dedicated `output` branch with `keep_files: true` and `concurrency` groups so they never overwrite each other or modify `main`.
