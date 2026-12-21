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

HOURS = 7 * 24
MAX_BRANCHES = 8
MAX_CHARS = 25000  # past about 30,000, Claude is shown only the first 2KB
REPLY_CHARS = (1600, 800, 400, 0)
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
    s = {"id": os.path.basename(path)[:-6], "branches": [], "prompt": None, "reply": None, "cwds": [], "last": None, "triage": False}
    with open(path, errors="replace") as f:
        for line in f:
            try:
                d = json.loads(line)
            except ValueError:
                continue
            if d.get("isSidechain") or d.get("type") not in ("user", "assistant"):
                continue
            cwd = d.get("cwd")
            if cwd and cwd not in s["cwds"][-1:]:
                s["cwds"].append(cwd)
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


def trim_reply(text, limit):
    m = FOOTER.search(text)
    if not m:
        return text[:limit]
    head = text[: m.start()].strip()
    return (head[:limit // 4] + "\n" + text[m.start():][:limit * 3 // 4]).strip()


def project_root(cwd, cache={}):
    """The repo a folder belongs to, or None. Only repos in the home folder count, so throwaway test repos in temp folders don't."""
    if cwd not in cache:
        common = run(["git", "rev-parse", "--path-format=absolute", "--git-common-dir"], cwd) if os.path.isdir(cwd) else None
        root = os.path.dirname(common) if common and common.endswith("/.git") else None
        home = os.path.realpath(os.path.expanduser("~"))
        cache[cwd] = root if root and (root + "/").startswith(home + "/") else None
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
    recent = run(["gh", "pr", "list", "--state", "all", "--limit", "200", "--json", fields], root)
    open_ = run(["gh", "pr", "list", "--state", "open", "--limit", "100", "--json", fields], root)
    if recent is None or open_ is None:
        return None, []
    open_ = json.loads(open_)
    found = {}
    for pr in json.loads(recent) + open_:
        found.setdefault(pr["headRefName"], pr)  # newest first
        found[pr["number"]] = pr
    return found, open_


def unmerged_work(s, root):
    """Work on the session's branch that the default branch does not have."""
    ahead = run(["git", "rev-list", "--count", f"origin/HEAD..{s['key']}", "--"], root)
    if ahead and ahead != "0":
        return True
    here = os.path.isdir(s["cwd"]) and run(["git", "branch", "--show-current"], s["cwd"]) == s["key"]
    return bool(here and run(["git", "status", "--porcelain"], s["cwd"]))


def needs_action(s, root, pr_map):
    pr_map = pr_map or {}
    if s["status"] == "busy":
        return True
    if s["key"] in pr_map:
        return pr_map[s["key"]]["state"] == "OPEN"
    if unmerged_work(s, root):
        return True
    if s["mentioned"]:
        return any(p["state"] == "OPEN" for p in s["mentioned"])
    return "NEEDS YOUR ATTENTION" in (s["reply"] or "")


def pick(sessions, root, pr_map):
    """The sessions worth showing. Open ones are each their own agent; closed ones collapse to the newest per branch."""
    shown, seen = [], {}
    for s in sorted(sessions, key=lambda s: s["last"], reverse=True):
        key = s["key"] = s["footer_branch"] or (s["branches"][-1] if s["branches"] else "(no branch)")
        s["older_sessions"] = 0
        if not s["status"]:
            if key in seen:
                seen[key]["older_sessions"] += 1
                continue
            seen[key] = s
        refs = dict.fromkeys(int(n) for n in PR_REF.findall(s["reply"] or ""))
        s["mentioned"] = [pr_map[n] for n in refs if pr_map and n in pr_map]
        if (s["status"] or sum(not x["status"] for x in shown) < MAX_BRANCHES) and needs_action(s, root, pr_map):
            shown.append(s)
    return shown


def project_lines(root, sessions, shown, pr_map, open_prs, limit):
    drafts = sum(1 for p in open_prs if p["isDraft"])
    working = sum(1 for s in sessions if s["status"] == "busy")
    yield f"\n=== PROJECT {os.path.basename(root)} ({root}), last active {age(max(s['last'] for s in sessions))}"
    if pr_map is None:
        yield "(could not read pull requests with gh)"
    else:
        yield f"pull request count line: {len(open_prs)} PRs open, {drafts} in draft"
    yield f"agent count line: {working} agent{'' if working == 1 else 's'} working on this project"
    yield "every open pull request, whatever its age:"
    for p in open_prs:
        yield (f"  #{p['number']} {p['title']!r} on branch {p['headRefName']}, {'draft' if p['isDraft'] else 'not draft'}, "
               f"opened {age(datetime.fromisoformat(p['createdAt'].replace('Z', '+00:00')))}, mergeable: {p['mergeable']}, {p['url']}")
    for s in shown:
        pr = (pr_map or {}).get(s["key"])
        started = f", started {age(s['started'])}" if s["started"] else ""
        yield f"\n--- branch {s['key']}"
        yield (f"session {s['id'][:8]}, last activity {age(s['last'])}{started}, live status: {s['status'] or 'closed'}{', name ' + s['name'] if s['name'] else ''}, "
               f"older sessions on this branch: {s['older_sessions']}")
        yield f"feature from its last reply: {s['feature'] or 'none'}"
        yield f"branches its folder had checked out: {', '.join(s['branches']) or 'none'}"
        yield f"folder: {s['cwd']}; {git_state(s['cwd'])}"
        yield f"pull request for this branch: {describe(pr) if pr else 'none'}"
        yield f"pull requests named in the last reply: {'; '.join(describe(p) for p in s['mentioned']) or 'none'}"
        yield f"first prompt: {(s['prompt'] or '')[:300]!r}"
        yield f"last reply:\n{trim_reply(s['reply'] or '(none yet)', limit)}"


def main():
    skip = sys.argv[1] if len(sys.argv) > 1 else ""
    live = live_statuses()
    cutoff = NOW.timestamp() - HOURS * 3600
    projects = {}
    for path in glob.glob(f"{HOME}/projects/*/*.jsonl"):
        if os.path.getmtime(path) < cutoff:
            continue
        s = read_session(path)
        if s["id"] == skip or s["triage"] or not s["last"] or not (s["reply"] or s["id"] in live):
            continue
        # The newest folder that is a real repo: a session may have ended in a temp folder or a deleted worktree.
        s["cwd"] = next((c for c in reversed(s["cwds"]) if project_root(c)), None)
        if not s["cwd"]:
            continue
        s["status"], s["name"], s["started"] = live.get(s["id"], (None, "", None))
        s["footer_branch"], s["feature"] = footer_labels(s["reply"])
        projects.setdefault(project_root(s["cwd"]), []).append(s)

    with ThreadPoolExecutor() as pool:
        all_prs = dict(zip(projects, pool.map(prs, projects)))
    ready = []
    for root, sessions in sorted(projects.items(), key=lambda kv: max(s["last"] for s in kv[1])):
        pr_map, open_prs = all_prs[root]
        shown = pick(sessions, root, pr_map)
        if shown or any(not p["isDraft"] for p in open_prs):
            ready.append((root, sessions, shown, pr_map, open_prs))

    print(f"Now: {NOW.astimezone():%a %b %d %H:%M}. Live status 'busy' means still running; any other value means the turn has ended.")
    if not ready:
        print("\nNo projects have agents working or anything that needs action.")
        return
    for limit in REPLY_CHARS:
        blocks = ["\n".join(project_lines(*p, limit)) for p in ready]
        if sum(map(len, blocks)) <= MAX_CHARS:
            break
    dropped = 0
    while len(blocks) > 1 and sum(map(len, blocks)) > MAX_CHARS:
        blocks.pop(0)
        dropped += 1
    print("\n".join(blocks)[:MAX_CHARS])
    if dropped:
        print(f"\nleft out line: {dropped} older project{'' if dropped == 1 else 's'} left out, too much to show")


main()
