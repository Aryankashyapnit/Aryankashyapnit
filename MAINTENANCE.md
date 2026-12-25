# Maintenance Guide — Aryan's Engineering Universe

## 1. Regenerating Animations

Activate the project virtual environment (`D:\Aryankashyapnit\.venv`) and run any generator script:

```powershell
python scripts/generate_hero.py
python scripts/generate_terminal.py
python scripts/generate_technology_universe.py
python scripts/generate_project_showcase.py
python scripts/generate_achievements.py
python scripts/fetch_github_data.py
python scripts/generate_analytics.py
python scripts/generate_contribution_city.py
python scripts/generate_dividers.py
python scripts/generate_footer.py
```

## 2. How GitHub Statistics Are Calculated

See `assets/analytics/METHODOLOGY.md` for full definitions. In brief:
- **Repos & Stars:** All non-fork public repositories owned by `Aryankashyapnit`.
- **Language Distribution:** Sum of measured language bytes across those repositories (not proficiency).
- **Contributions & Streaks:** Exact 365-day inclusive UTC calendar window sliced from `contributionsCollection.contributionCalendar`.

## 3. Scheduled Workflows

- `.github/workflows/snake.yml` (`00:15 UTC` daily)
- `.github/workflows/update-analytics.yml` (`00:30 UTC` daily)
- `.github/workflows/pacman.yml` (`00:45 UTC` daily)

All three share `concurrency: group: output-branch-publish` (`cancel-in-progress: false`) and publish to the `output` branch with `keep_files: true`, preventing concurrent overwrites and leaving `main` untouched.

## 4. Adding Future Projects

1. Add project metadata to `assets/projects/projects.json`.
2. Add a dedicated renderer function in `scripts/generate_project_showcase.py`.
3. Run `python scripts/generate_project_showcase.py` and add the card to `README.md`.

## 5. Updating Achievements

Edit `assets/achievements/achievements.json` and `scripts/generate_achievements.py`, then re-run `python scripts/generate_achievements.py`.

## 6. Changing Social Links

Update the verified links in the `About Me` / `Connect` section and footer of `README.md`.

## 7. Troubleshooting Failed Workflows

- Check the **Actions** tab on GitHub for the failing job log.
- Ensure `Settings -> Actions -> General -> Workflow permissions` allows **Read and write permissions** (or `permissions: contents: write` in YAML).
- You can manually re-run any workflow via **Actions -> Run workflow** (`workflow_dispatch`).
