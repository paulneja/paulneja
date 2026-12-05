#!/usr/bin/env python3
import json, os, sys, urllib.request

LOGIN = os.environ.get("PROFILE_LOGIN", "paulneja")
QUERY = """
query($login: String!) {
  user(login: $login) {
    avatarUrl(size: 256)
    followers { totalCount }
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount } }
      }
    }
    repositories(first: 100, ownerAffiliations: OWNER, privacy: PUBLIC, isFork: false) {
      totalCount
      nodes {
        name description stargazerCount
        primaryLanguage { name }
        languages(first: 20) { edges { size node { name } } }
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
    repos = user["repositories"]
    data = {
        "login": LOGIN,
        "avatar": user["avatarUrl"],
        "followers": user["followers"]["totalCount"],
        "public_repos": repos["totalCount"],
        "contributions": cal["totalContributions"],
        "weeks": [[[d["date"], d["contributionCount"]] for d in w["contributionDays"]] for w in cal["weeks"]],
        "repos": {
            r["name"]: {
                "description": r["description"],
                "stars": r["stargazerCount"],
                "language": (r["primaryLanguage"] or {}).get("name"),
                "languages": {e["node"]["name"]: e["size"] for e in r["languages"]["edges"]},
            }
            for r in repos["nodes"]
        },
    }
    with open(out, "w") as f:
        json.dump(data, f, indent=1)
        f.write("\n")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "data.json")
