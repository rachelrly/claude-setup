#!/usr/bin/env python3
"""Print recent Claude Code sessions per project, for the /triage command."""

import glob
import json
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

HOURS = 48
MAX_BRANCHES = 8
HIDDEN_BRANCH = "pr-screenshots"  # only stores images for pull requests
HOME = os.path.expanduser("~/.claude")
PR_REF = re.compile(r"(?:/pull/|PR #|PRs? #|, #| and #)(\d+)")
FOOTER = re.compile(r"^(BRANCH|FEATURE|PR|DONE|FAILED|UNSURE):|^NEEDS YOUR ATTENTION", re.M)
LABEL = re.compile(r"^(BRANCH|FEATURE): *(.+)$", re.M)
NOW = datetime.now(timezone.utc)


def run(args, cwd):
    try:
        out = subprocess.run(args, cwd=cwd, capture_output=True, text=True, timeout=20)
        return out.stdout.strip() if out.returncode == 0 else None
    except (OSError, subprocess.TimeoutExpired):
        return None


def age(ts):
    mins = int((NOW - ts).total_seconds() // 60)
    if mins < 60:
        return f"{mins}m ago"
    if mins < 48 * 60:
        return f"{mins // 60}h ago"
    return f"{mins // 1440}d ago"


def live_statuses():
    """Session id -> (status, terminal name, start time) for Claude Code processes still alive."""
    out = {}
    for path in glob.glob(f"{HOME}/sessions/*.json"):
        try:
            d = json.load(open(path))
            os.kill(d["pid"], 0)
            started = datetime.fromtimestamp(d["startedAt"] / 1000, timezone.utc) if d.get("startedAt") else None
            out[d["sessionId"]] = (d.get("status", "unknown"), d.get("name", ""), started)
        except (OSError, ValueError, KeyError):
            pass
    return out


def text_of(content):
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(c.get("text", "") for c in content if c.get("type") == "text")
    return ""


def read_session(path):
    s = {"id": os.path.basename(path)[:-6], "branches": [], "prompt": None, "reply": None, "cwd": None, "last": None, "triage": False}
    with open(path, errors="replace") as f:
        for line in f:
            try:
                d = json.loads(line)
            except ValueError:
                continue
            if d.get("isSidechain") or d.get("type") not in ("user", "assistant"):
                continue
            s["cwd"] = d.get("cwd") or s["cwd"]
            b = d.get("gitBranch")
            if b and b not in ("HEAD", HIDDEN_BRANCH) and b not in s["branches"]:
                s["branches"].append(b)
            if d.get("timestamp"):
                s["last"] = datetime.fromisoformat(d["timestamp"].replace("Z", "+00:00"))
            text = text_of((d.get("message") or {}).get("content")).strip()
            if not text:
                continue
            if d["type"] == "assistant":
                s["reply"] = text
            elif "<command-name>/triage" in text:
                s["triage"] = True
            elif not d.get("isMeta") and not text.startswith("<"):
                # A session whose last request was /triage has only a dashboard to show, so it is left out.
                s["triage"] = False
                s["prompt"] = s["prompt"] or text
    return s


def footer_labels(text):
    """BRANCH and FEATURE from a reply's footer. The checked-out branch is often not the one the session worked on."""
    found = dict(LABEL.findall(text or ""))
    names = [n.strip() for n in found.get("BRANCH", "").split(",")]
    branch = next((n for n in names if n and n != HIDDEN_BRANCH), None)
    return branch, found.get("FEATURE", "").strip() or None


def trim_reply(text):
    m = FOOTER.search(text)
    if not m:
        return text[:600]
    head = text[: m.start()].strip()
    return (head[:400] + "\n" + text[m.start():][:1200]).strip()


def project_root(cwd, cache={}):
    if cwd not in cache:
        common = run(["git", "rev-parse", "--path-format=absolute", "--git-common-dir"], cwd) if os.path.isdir(cwd) else None
        root = os.path.dirname(common) if common and common.endswith("/.git") else cwd
        cache[cwd] = root
    return cache[cwd]


def git_state(cwd):
    if not os.path.isdir(cwd):
        return "folder no longer exists"
    branch = run(["git", "branch", "--show-current"], cwd)
    if branch is None:
        return "not a git repo"
    dirty = run(["git", "status", "--porcelain"], cwd) or ""
    dirty_n = len([l for l in dirty.splitlines() if l.strip()])
    ahead = run(["git", "rev-list", "--count", "@{u}..HEAD"], cwd)
    pushed = "no upstream (never pushed)" if ahead is None else f"{ahead} unpushed commits"
    return f"checked out: {branch}; {dirty_n} uncommitted files; {pushed}"


def describe(pr):
    return (f"#{pr['number']} {pr['title']!r} on branch {pr['headRefName']}, {pr['state']}{' draft' if pr['isDraft'] else ''}, "
            f"review: {pr['reviewDecision'] or 'none'}, mergeable: {pr['mergeable']}, {pr['url']}")


def prs(root):
    """(branch or number -> pull request, every open pull request). Open ones are listed whatever their age."""
    fields = "number,title,headRefName,state,isDraft,reviewDecision,mergeable,url,createdAt"
    recent = run(["gh", "pr", "list", "--state", "all", "--limit", "50", "--json", fields], root)
    open_ = run(["gh", "pr", "list", "--state", "open", "--limit", "100", "--json", fields], root)
    if recent is None or open_ is None:
        return None, []
    open_ = json.loads(open_)
    found = {}
    for pr in json.loads(recent) + open_:
        found.setdefault(pr["headRefName"], pr)  # newest first
        found[pr["number"]] = pr
    return found, open_


def main():
    skip = sys.argv[1] if len(sys.argv) > 1 else ""
    live = live_statuses()
    cutoff = NOW.timestamp() - HOURS * 3600
    projects = {}
    for path in glob.glob(f"{HOME}/projects/*/*.jsonl"):
        if os.path.getmtime(path) < cutoff:
            continue
        s = read_session(path)
        if s["id"] == skip or s["triage"] or not s["cwd"] or not s["last"] or not (s["reply"] or s["id"] in live):
            continue
        s["status"], s["name"], s["started"] = live.get(s["id"], (None, "", None))
        s["footer_branch"], s["feature"] = footer_labels(s["reply"])
        projects.setdefault(project_root(s["cwd"]), []).append(s)

    print(f"Now: {NOW.astimezone():%a %b %d %H:%M}. Live status 'busy' means still running; any other value means the turn has ended.")
    order = sorted(projects.items(), key=lambda kv: max(s["last"] for s in kv[1]))
    with ThreadPoolExecutor() as pool:
        all_prs = dict(zip(projects, pool.map(prs, projects)))
    for root, sessions in order:
        sessions.sort(key=lambda s: s["last"], reverse=True)
        pr_map, open_prs = all_prs[root]
        drafts = sum(1 for p in open_prs if p["isDraft"])
        working = sum(1 for s in sessions if s["status"] == "busy")
        print(f"\n=== PROJECT {os.path.basename(root)} ({root}), last active {age(sessions[0]['last'])}")
        if pr_map is None:
            print("(could not read pull requests with gh)")
        else:
            print(f"pull request count line: {len(open_prs)} PRs open, {drafts} in draft")
        print(f"agent count line: {working} agent{'' if working == 1 else 's'} working on this project")
        print("every open pull request, whatever its age:")
        for p in open_prs:
            print(f"  #{p['number']} {p['title']!r} on branch {p['headRefName']}, {'draft' if p['isDraft'] else 'not draft'}, "
                  f"opened {age(datetime.fromisoformat(p['createdAt'].replace('Z', '+00:00')))}, mergeable: {p['mergeable']}, {p['url']}")
        # Open sessions are each their own agent; closed ones collapse to the newest per branch.
        shown, seen = [], {}
        for s in sessions:
            key = s["key"] = s["footer_branch"] or (s["branches"][-1] if s["branches"] else "(no branch)")
            s["older_sessions"] = 0
            if s["status"]:
                shown.append(s)
            elif key in seen:
                seen[key]["older_sessions"] += 1
            elif len(seen) < MAX_BRANCHES:
                seen[key] = s
                shown.append(s)
        for s in shown:
            key = s["key"]
            pr = (pr_map or {}).get(key)
            refs = dict.fromkeys(int(n) for n in PR_REF.findall(s["reply"] or ""))
            mentioned = [describe(pr_map[n]) for n in refs if pr_map and n in pr_map]
            print(f"\n--- branch {key}")
            started = f", started {age(s['started'])}" if s["started"] else ""
            print(f"session {s['id'][:8]}, last activity {age(s['last'])}{started}, live status: {s['status'] or 'closed'}{', name ' + s['name'] if s['name'] else ''}, "
                  f"older sessions on this branch: {s['older_sessions']}")
            print(f"feature from its last reply: {s['feature'] or 'none'}")
            print(f"branches its folder had checked out: {', '.join(s['branches']) or 'none'}")
            print(f"folder: {s['cwd']}; {git_state(s['cwd'])}")
            print(f"pull request for this branch: {describe(pr) if pr else 'none'}")
            print(f"pull requests named in the last reply: {'; '.join(mentioned) or 'none'}")
            print(f"first prompt: {(s['prompt'] or '')[:300]!r}")
            print(f"last reply:\n{trim_reply(s['reply'] or '(none yet)')}")


main()
