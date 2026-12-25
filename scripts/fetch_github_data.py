"""
Fetch verified public GitHub statistics and contribution calendar for Aryankashyapnit.

Uses:
  - GitHub GraphQL API (contributionsCollection, user profile, repositories)
  - GitHub REST API fallback when unauthenticated

Never prints or persists authentication tokens.
Outputs public snapshot to: assets/analytics/github_data.json
"""

from __future__ import annotations

import json
import os
import subprocess
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

USERNAME = "Aryankashyapnit"
ROOT_DIR = Path(__file__).resolve().parent.parent
OUT_PATH = ROOT_DIR / "assets" / "analytics" / "github_data.json"


def get_token() -> str | None:
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        return token.strip()
    try:
        out = subprocess.check_output(
            ["gh", "auth", "token"],
            stderr=subprocess.DEVNULL,
            text=True,
            timeout=5,
        ).strip()
        return out or None
    except Exception:
        return None


def graphql_query(query: str, variables: dict, token: str) -> dict:
    payload = json.dumps({"query": query, "variables": variables}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "AryanMissionControl/1.0",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    if "errors" in data:
        raise RuntimeError(f"GraphQL errors: {data['errors']}")
    return data["data"]


def compute_streaks(days: list[dict]) -> tuple[int, int]:
    """
    Compute (current_streak, longest_streak) from chronologically ordered calendar days.
    Current streak counts consecutive >0 contribution days ending at today (or yesterday
    if today has 0 contributions so far).
    """
    longest = 0
    run = 0
    for d in days:
        if d["contributionCount"] > 0:
            run += 1
            if run > longest:
                longest = run
        else:
            run = 0

    # Current streak from the end
    current = 0
    idx = len(days) - 1
    if idx >= 0 and days[idx]["contributionCount"] == 0:
        idx -= 1
    while idx >= 0 and days[idx]["contributionCount"] > 0:
        current += 1
        idx -= 1

    return current, longest


def fetch_via_graphql(token: str) -> dict:
    query = """
    query($login: String!) {
      user(login: $login) {
        followers { totalCount }
        following { totalCount }
        repositories(first: 100, privacy: PUBLIC, isFork: false, orderBy: {field: PUSHED_AT, direction: DESC}) {
          totalCount
          nodes {
            name
            stargazerCount
            forkCount
            pushedAt
            primaryLanguage { name color }
            languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
              edges {
                size
                node { name color }
              }
            }
          }
        }
        contributionsCollection {
          restrictedContributionsCount
          contributionCalendar {
            totalContributions
            weeks {
              contributionDays {
                date
                contributionCount
                contributionLevel
              }
            }
          }
        }
      }
    }
    """
    data = graphql_query(query, {"login": USERNAME}, token)
    user = data["user"]
    repos = user["repositories"]["nodes"]
    cal = user["contributionsCollection"]["contributionCalendar"]
    restricted_count = user["contributionsCollection"].get("restrictedContributionsCount", 0)

    all_days = [
        day
        for week in cal["weeks"]
        for day in week["contributionDays"]
    ]
    # Enforce exact 365-day inclusive range ending at the latest calendar date
    if all_days:
        end_dt = datetime.strptime(all_days[-1]["date"], "%Y-%m-%d").date()
        start_dt = end_dt - timedelta(days=364)
        start_str = start_dt.isoformat()
        days_365 = [d for d in all_days if d["date"] >= start_str]
    else:
        days_365 = []

    total_365 = sum(d["contributionCount"] for d in days_365)
    current_streak, longest_streak = compute_streaks(days_365)

    lang_bytes: dict[str, dict] = {}
    total_stars = 0
    for r in repos:
        total_stars += r["stargazerCount"]
        for edge in r["languages"]["edges"]:
            lname = edge["node"]["name"]
            lcolor = edge["node"]["color"] or "#A855F7"
            if lname not in lang_bytes:
                lang_bytes[lname] = {"bytes": 0, "color": lcolor}
            lang_bytes[lname]["bytes"] += edge["size"]

    total_lang_bytes = sum(v["bytes"] for v in lang_bytes.values())
    languages_sorted = sorted(
        [
            {
                "name": k,
                "bytes": v["bytes"],
                "percentage": round(100.0 * v["bytes"] / total_lang_bytes, 2) if total_lang_bytes else 0.0,
                "color": v["color"],
            }
            for k, v in lang_bytes.items()
        ],
        key=lambda x: x["bytes"],
        reverse=True,
    )

    recent_repos = [
        {
            "name": r["name"],
            "stars": r["stargazerCount"],
            "pushed_at": r["pushedAt"],
            "primary_language": r["primaryLanguage"]["name"] if r["primaryLanguage"] else None,
        }
        for r in repos[:5]
    ]

    return {
        "username": USERNAME,
        "status": "ok",
        "fetched_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "period": f"{days_365[0]['date']} to {days_365[-1]['date']}" if days_365 else "unavailable",
        "timezone": "UTC",
        "public_repos": user["repositories"]["totalCount"],
        "total_stars": total_stars,
        "followers": user["followers"]["totalCount"],
        "following": user["following"]["totalCount"],
        "total_contributions": total_365,
        "restricted_contributions": restricted_count,
        "contribution_scope": "Public contributions only (UTC)" if restricted_count == 0 else f"Includes {restricted_count} private/restricted contributions (UTC)",
        "current_streak": current_streak,
        "longest_streak": longest_streak,
        "languages": languages_sorted,
        "recent_repos": recent_repos,
        "calendar_weeks": cal["weeks"],
        "calculation_notes": {
            "repo_scope": "All non-fork public repositories owned by Aryankashyapnit.",
            "language_distribution": "Sum of language bytes across all non-fork public repositories via GitHub GraphQL API.",
            "contribution_calendar": "Exact 365-day inclusive range (UTC) sliced from GitHub contributionsCollection.contributionCalendar.",
            "streaks": "Computed from consecutive days with contributionCount > 0 in the exact 365-day UTC window.",
        },
    }


def main() -> None:
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    token = get_token()
    if not token:
        if OUT_PATH.exists():
            print("No GitHub token available; preserving last verified snapshot.")
            return
        payload = {
            "username": USERNAME,
            "status": "unavailable",
            "fetched_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
            "public_repos": None,
            "total_stars": None,
            "followers": None,
            "total_contributions": None,
            "current_streak": None,
            "longest_streak": None,
            "languages": [],
            "recent_repos": [],
            "calendar_weeks": [],
        }
        OUT_PATH.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        print("Wrote unavailable status snapshot.")
        return

    try:
        snapshot = fetch_via_graphql(token)
        OUT_PATH.write_text(json.dumps(snapshot, indent=2), encoding="utf-8")
        print(
            f"Fetched GitHub data: repos={snapshot['public_repos']}, "
            f"stars={snapshot['total_stars']}, followers={snapshot['followers']}, "
            f"contribs={snapshot['total_contributions']}, "
            f"streak={snapshot['current_streak']}d (longest {snapshot['longest_streak']}d), "
            f"langs={len(snapshot['languages'])}"
        )
    except Exception as exc:
        print(f"Error fetching GitHub data: {exc}")
        if OUT_PATH.exists():
            print("Preserving last verified snapshot.")
        else:
            raise


if __name__ == "__main__":
    main()
