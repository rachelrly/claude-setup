#!/usr/bin/env python3
"""List the pull request comments still waiting for an answer, and post answers.

pr-comments.py list <pr link>
pr-comments.py answer <pr link> <id> <accepted|rejected|discuss|noted> <reason file>

An accepted answer also resolves its thread. Each answer carries a hidden marker
naming the comment it answers. That marker is the only record of what was handled,
so any session on any machine can carry on.
"""
import json
import re
import subprocess
import sys

LABELS = {"accepted": "Accepted", "rejected": "Rejected", "discuss": "Needs discussion", "noted": "No action needed"}
MARKER = re.compile(r"<!-- answer-comments: (\S+) -->")
# These only post deploy status, and edit it on every push.
STATUS_BOTS = {"vercel", "netlify"}

FIELDS = "id databaseId url body createdAt lastEditedAt viewerDidAuthor authorAssociation author { login __typename }"
CONNECTIONS = {
    "reviewThreads": f"id isResolved path line originalLine comments(first: 100) {{ nodes {{ {FIELDS} state }} }}",
    "comments": FIELDS,
    "reviews": f"{FIELDS} state",
}


def gh(*args, stdin=None):
    result = subprocess.run(["gh", *args], input=stdin, capture_output=True, text=True)
    if result.returncode:
        sys.exit(f"gh failed: {result.stderr.strip() or result.stdout.strip()}")
    return json.loads(result.stdout)


def fetch(owner, repo, number, connection):
    query = f"""query($owner: String!, $repo: String!, $number: Int!, $endCursor: String) {{
      repository(owner: $owner, name: $repo) {{ pullRequest(number: $number) {{
        {connection}(first: 100, after: $endCursor) {{
          nodes {{ {CONNECTIONS[connection]} }} pageInfo {{ hasNextPage endCursor }}
        }} }} }} }}"""
    pages = gh("api", "graphql", "--paginate", "--slurp", "-f", f"query={query}",
               "-f", f"owner={owner}", "-f", f"repo={repo}", "-F", f"number={number}")
    return [node for page in pages for node in page["data"]["repository"]["pullRequest"][connection]["nodes"]]


def is_answer(comment):
    # Only this account's markers count, so nobody else can mark a comment as handled.
    return comment["viewerDidAuthor"] and MARKER.search(comment["body"])


def closed_by_hand(thread):
    """Resolved without an accepted answer. After one, a new reply must still be seen."""
    accepted = any(is_answer(c) and c["body"].startswith(f"**{LABELS['accepted']}:**") for c in thread["comments"]["nodes"])
    return thread["isResolved"] and not accepted


def only_links_to_threads(comment):
    """The review bot's summary, when all it does is link to its own line comments."""
    bullets = re.findall(r"^\s*[-*] .*", comment["body"], re.M)
    return "<!-- llm-review -->" in comment["body"] and bullets and all("#discussion_r" in b for b in bullets)


def waiting(owner, repo, number):
    """Every item with no answer newer than its last edit: (comment to answer, its thread or None)."""
    threads = fetch(owner, repo, number, "reviewThreads")
    general = fetch(owner, repo, number, "comments") + fetch(owner, repo, number, "reviews")

    answered = {}
    for comment in general + [c for t in threads for c in t["comments"]["nodes"]]:
        if is_answer(comment):
            comment_id = MARKER.search(comment["body"]).group(1)
            answered[comment_id] = max(answered.get(comment_id, ""), comment["createdAt"])

    items = []
    for thread in threads:
        # PENDING is a review its author has not submitted yet.
        written = [c for c in thread["comments"]["nodes"] if not is_answer(c) and c["state"] != "PENDING"]
        if written and not closed_by_hand(thread):
            items.append((written[-1], thread))
    for comment in general:
        author = (comment["author"] or {}).get("login")
        if (comment["body"].strip() and not is_answer(comment) and comment.get("state") != "PENDING"
                and author not in STATUS_BOTS and not only_links_to_threads(comment)):
            items.append((comment, None))
    return [(c, t) for c, t in items
            if c["id"] not in answered or (c["lastEditedAt"] or "") > answered[c["id"]]]


def describe(comment):
    author = comment["author"] or {"login": "deleted account", "__typename": "User"}
    role = "bot" if author["__typename"] == "Bot" else comment["authorAssociation"]
    return f"{author['login']} ({role}): {comment['body'].strip()}"


def show(items):
    if not items:
        print("Nothing is waiting for an answer.")
        return
    print(f"{len(items)} waiting for an answer.")
    for comment, thread in items:
        print(f"\n=== id {comment['id']}\n{comment['url']}")
        if thread:
            print(f"on {thread['path']}:{thread['line'] or thread['originalLine'] or 'whole file'}")
            for earlier in thread["comments"]["nodes"]:
                if earlier["state"] != "PENDING":
                    print(describe(earlier))
        else:
            print(describe(comment))


def answer(owner, repo, number, items, comment_id, decision, reason):
    match = [(c, t) for c, t in items if c["id"] == comment_id]
    if not match:
        sys.exit(f"{comment_id} is not waiting for an answer. Someone may have replied since: run list again.")
    comment, thread = match[0]
    body = f"**{LABELS[decision]}:** {reason}\n\n<!-- answer-comments: {comment_id} -->"
    if thread:
        first = thread["comments"]["nodes"][0]["databaseId"]
        path = f"repos/{owner}/{repo}/pulls/{number}/comments/{first}/replies"
    else:
        path = f"repos/{owner}/{repo}/issues/{number}/comments"
        body = f"Answering {comment['url']}\n\n{body}"
    print(gh("api", path, "--method", "POST", "--input", "-", stdin=json.dumps({"body": body}))["html_url"])
    if thread and decision == "accepted":
        gh("api", "graphql", "-f", f"id={thread['id']}", "-f",
           "query=mutation($id: ID!) { resolveReviewThread(input: {threadId: $id}) { thread { id } } }")
        print("Thread resolved.")


def main():
    args = sys.argv[1:]
    link = re.match(r"https://github\.com/([^/]+)/([^/]+)/pull/(\d+)", args[1]) if len(args) > 1 else None
    if not link or (args[0], len(args)) not in {("list", 2), ("answer", 5)}:
        sys.exit(__doc__)
    if args[0] == "list":
        show(waiting(*link.groups()))
        return
    comment_id, decision, reason_file = args[2:]
    if decision not in LABELS:
        sys.exit(f"The decision must be one of: {', '.join(LABELS)}")
    with open(reason_file) as f:
        reason = f.read().strip()
    if not reason:
        sys.exit("Every answer needs a reason.")
    answer(*link.groups(), waiting(*link.groups()), comment_id, decision, reason)


if __name__ == "__main__":
    main()
