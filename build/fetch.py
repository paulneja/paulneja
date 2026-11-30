#!/usr/bin/env python3
import json, os, sys, urllib.request

LOGIN = os.environ.get("PROFILE_LOGIN", "paulneja")
QUERY = """
query($login: String!) {
  user(login: $login) {
    followers { totalCount }
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount weekday } }
      }
    }
    repositories(first: 100, ownerAffiliations: OWNER, privacy: PUBLIC, isFork: false) {
      nodes {
        name description stargazerCount forkCount pushedAt
        primaryLanguage { name }
        latestRelease { tagName publishedAt }
      }
    }
  }
}
"""


def main(out):
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if not token:
        sys.exit("GITHUB_TOKEN is not set")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": LOGIN}}).encode(),
        headers={"Authorization": f"bearer {token}", "User-Agent": "profile-build"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        body = json.load(r)
    if body.get("errors"):
        sys.exit(json.dumps(body["errors"]))
    user = body["data"]["user"]
    cal = user["contributionsCollection"]["contributionCalendar"]
    days = [d for w in cal["weeks"] for d in w["contributionDays"]]
    data = {
        "login": LOGIN,
        "followers": user["followers"]["totalCount"],
        "contributions": {
            "total": cal["totalContributions"],
            "days": [[d["date"], d["contributionCount"]] for d in days],
        },
        "repos": {
            r["name"]: {
                "description": r["description"],
                "stars": r["stargazerCount"],
                "forks": r["forkCount"],
                "language": (r["primaryLanguage"] or {}).get("name"),
                "pushed": r["pushedAt"],
                "release": (r["latestRelease"] or {}).get("tagName"),
            }
            for r in user["repositories"]["nodes"]
        },
    }
    with open(out, "w") as f:
        json.dump(data, f, indent=1)
        f.write("\n")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "data.json")
