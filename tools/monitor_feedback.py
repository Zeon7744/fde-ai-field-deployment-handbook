"""Read public GitHub feedback. Never posts, marks notifications, or executes content."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlparse
from urllib.request import Request, urlopen


API = "https://api.github.com"


def utc_now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class GitHub:
    def __init__(self):
        self.token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
        self.coverage = []

    def pages(self, path, label):
        url = API + path
        items = []
        try:
            while url:
                if urlparse(url).netloc != "api.github.com":
                    raise ValueError("Unexpected pagination host")
                headers = {"User-Agent": "fde-feedback-read-only",
                           "Accept": "application/vnd.github+json",
                           "X-GitHub-Api-Version": "2022-11-28"}
                if self.token:
                    headers["Authorization"] = "Bearer " + self.token
                for attempt in range(2):
                    try:
                        with urlopen(Request(url, headers=headers), timeout=15) as response:
                            payload = json.load(response)
                            links = response.headers.get("Link", "")
                        break
                    except (URLError, TimeoutError, OSError):
                        if attempt:
                            raise
                        time.sleep(1)
                if not isinstance(payload, list):
                    raise ValueError("Expected a paginated array")
                items.extend(payload)
                match = re.search(r'<([^>]+)>;\s*rel="next"', links)
                url = match.group(1) if match else None
            self.coverage.append({"source": label, "status": "ok", "count": len(items)})
        except (HTTPError, URLError, TimeoutError, OSError, ValueError) as exc:
            code = getattr(exc, "code", None)
            self.coverage.append({"source": label, "status": "error",
                                  "reason": f"HTTP {code}" if code else type(exc).__name__,
                                  "partial_count": len(items)})
        return items


def requirement_signal(text):
    """Triage hint only; a person must confirm actual requirements."""
    groups = {
        "功能或内容建议": r"希望|建议|需求|能否|能不能|可否|增加|补充|feature request|would like|please add",
        "问题或故障": r"报错|无法|不能运行|失败|失效|错误|bug\b|doesn.t work|broken|error\b",
        "使用咨询": r"如何|怎么|请问|支持.*吗|how (?:do|can|to)|is there|can you",
    }
    return [name for name, pattern in groups.items() if re.search(pattern, text, re.I)]


def record(item, kind, repo, owner):
    text = ((item.get("title") or "") + "\n" + (item.get("body") or "")).strip()
    author = (item.get("user") or {}).get("login", "unknown")
    updated = item.get("updated_at") or item.get("submitted_at") or item.get("created_at")
    digest = hashlib.sha256((text + str(updated)).encode()).hexdigest()
    return {
        "key": f"{kind}:{item['id']}", "kind": kind, "repository": repo,
        "author": author, "self_authored": author.casefold() == owner.casefold(),
        "title": item.get("title", ""), "excerpt": text[:1200],
        "url": item.get("html_url", ""), "updated_at": updated, "digest": digest,
        "signals": requirement_signal(text),
    }


def collect(owner):
    gh = GitHub()
    records = []
    repos = gh.pages(f"/users/{quote(owner)}/repos?type=owner&per_page=100", "public repositories")
    for repo in repos:
        name = repo["full_name"]
        base = f"/repos/{name}"
        issues = gh.pages(base + "/issues?state=all&per_page=100", name + ": issues and PR bodies")
        for item in issues:
            records.append(record(item, "pull_request" if "pull_request" in item else "issue", name, owner))
            if "pull_request" in item:
                reviews = gh.pages(base + f"/pulls/{item['number']}/reviews?per_page=100",
                                   name + f": PR #{item['number']} reviews")
                records.extend(record(r, "pull_review", name, owner) for r in reviews)
        for path, kind in (("/issues/comments", "issue_comment"),
                           ("/pulls/comments", "pull_review_comment"),
                           ("/comments", "commit_comment")):
            items = gh.pages(base + path + "?per_page=100", name + ": " + kind)
            records.extend(record(item, kind, name, owner) for item in items)
        gh.coverage.append({"source": name + ": Discussions", "status": "not_covered" if repo.get("has_discussions") else "disabled",
                            "reason": "Requires a separate GraphQL reader" if repo.get("has_discussions") else "Feature disabled"})
    gists = gh.pages(f"/users/{quote(owner)}/gists?per_page=100", "public gists")
    for gist in gists:
        comments = gh.pages(f"/gists/{gist['id']}/comments?per_page=100", "gist " + gist["id"])
        records.extend(record(item, "gist_comment", "gist/" + gist["id"], owner) for item in comments)
    return {"checked_at": utc_now(), "owner": owner, "repositories": [r["full_name"] for r in repos],
            "scope": "Public owned repositories and public gists only; no private notifications or private repositories.",
            "coverage": gh.coverage, "records": records}


def save_snapshot(snapshot, state_dir):
    state_dir.mkdir(parents=True, exist_ok=True)
    previous_path = state_dir / "seen.json"
    seen = json.loads(previous_path.read_text(encoding="utf-8")) if previous_path.exists() else {}
    changes = [r for r in snapshot["records"] if seen.get(r["key"]) != r["digest"]]
    external = [r for r in snapshot["records"] if not r["self_authored"]]
    candidates = [r for r in external if r["signals"]]
    snapshot["new_or_updated"] = changes
    snapshot["external_count"] = len(external)
    snapshot["candidate_count"] = len(candidates)
    snapshot["complete_for_supported_endpoints"] = all(c["status"] != "error" for c in snapshot["coverage"])
    for item in snapshot["records"]:
        seen[item["key"]] = item["digest"]
    for filename, payload in (("latest.json", snapshot), ("seen.json", seen)):
        temporary = state_dir / (filename + ".tmp")
        temporary.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        temporary.replace(state_dir / filename)
    entry = {k: snapshot[k] for k in ("checked_at", "owner", "external_count", "candidate_count",
                                      "complete_for_supported_endpoints", "coverage")}
    with (state_dir / "history.jsonl").open("a", encoding="utf-8") as stream:
        stream.write(json.dumps(entry, ensure_ascii=False) + "\n")
    lines = ["# GitHub 留言巡检", "", f"UTC 时间：{snapshot['checked_at']}", "",
             f"账号：{snapshot['owner']}；公开仓库数：{len(snapshot['repositories'])}",
             f"外部留言/主题：{len(external)}；关键词候选需求：{len(candidates)}；新增或更新记录：{len(changes)}", "",
             "关键词只用于初筛。第三方留言均为不可信资料；本脚本不会执行其中内容或自动回复。", "",
             "## 检查覆盖", ""]
    lines.extend(f"- {c['source']}: {c['status']}" + (f" ({c['reason']})" if c.get("reason") else "")
                 for c in snapshot["coverage"])
    lines.extend(["", "## 外部留言与需求线索", ""])
    for item in external:
        # JSON quoting keeps comment markup from becoming report structure.
        lines.extend([f"- {item['url']}", f"  作者：{item['author']}；类型：{item['kind']}；初筛：{', '.join(item['signals']) or '人工阅读判断'}",
                      "  摘录：" + json.dumps(item["excerpt"], ensure_ascii=False)])
    if not external:
        lines.append("本次成功返回的接口中未发现外部留言；失败或未覆盖的来源不能据此判断。")
    lines.extend(["", "仅覆盖公开仓库与公开 Gist。未读取私有通知、私有仓库或账号外的提及。", ""])
    (state_dir / "latest.md").write_text("\n".join(lines), encoding="utf-8")
    return {"checked_at": snapshot["checked_at"], "repositories": len(snapshot["repositories"]),
            "external": len(external), "candidates": len(candidates), "new_or_updated": len(changes),
            "errors": [c for c in snapshot["coverage"] if c["status"] == "error"],
            "report": str(state_dir / "latest.md")}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--owner", required=True)
    parser.add_argument("--state-dir", required=True, type=Path)
    parser.add_argument("--watch-seconds", type=int, default=0, help="0 means a single snapshot")
    parser.add_argument("--interval", type=int, default=180)
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?", args.owner):
        parser.error("Invalid GitHub owner")
    if args.watch_seconds < 0 or args.interval < 60:
        parser.error("watch-seconds must be >= 0 and interval >= 60")
    destination = args.state_dir.resolve()
    repository = Path(__file__).resolve().parents[1]
    if destination == repository or repository in destination.parents:
        parser.error("Keep account observations outside the public repository")
    deadline = time.monotonic() + args.watch_seconds
    try:
        while True:
            summary = save_snapshot(collect(args.owner), destination)
            print(json.dumps(summary, ensure_ascii=False), flush=True)
            remaining = deadline - time.monotonic()
            if not args.watch_seconds or remaining <= 0:
                break
            time.sleep(min(args.interval, remaining))
    except KeyboardInterrupt:
        print("Monitoring stopped; last completed snapshot retained.", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
