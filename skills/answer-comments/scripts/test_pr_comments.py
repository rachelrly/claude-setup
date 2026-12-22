import json
import os
import subprocess
import sys
import tempfile
import unittest

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pr-comments.py")
LINK = "https://github.com/me/app/pull/7"

# Stands in for GitHub: serves the comments in github.json and records what is posted.
FAKE_GH = f"""#!{sys.executable}
import json, os, sys
folder = os.path.dirname(os.path.abspath(__file__))
posted = os.path.join(folder, "posted.json")
if any("resolveReviewThread" in a for a in sys.argv):
    reply = json.load(open(posted))
    json.dump({{**reply, "resolved": next(a[3:] for a in sys.argv if a.startswith("id="))}}, open(posted, "w"))
    print("{{}}")
elif "graphql" in sys.argv:
    data = json.load(open(os.path.join(folder, "github.json")))
    query = next(a for a in sys.argv if a.startswith("query="))
    name = next(n for n in data if n + "(first: 100, after" in query)
    print(json.dumps([{{"data": {{"repository": {{"pullRequest": {{name: {{"nodes": data[name]}}}}}}}}}}]))
else:
    json.dump({{"path": sys.argv[2], **json.load(sys.stdin)}}, open(posted, "w"))
    print(json.dumps({{"html_url": "https://github.com/posted"}}))
"""


def comment(id, body, at="2026-01-01", edited=None, mine=False, login="github-actions", state="SUBMITTED"):
    return {"id": id, "databaseId": int(id[1:]), "url": f"{LINK}#{id}", "body": body, "createdAt": at,
            "lastEditedAt": edited, "viewerDidAuthor": mine, "authorAssociation": "NONE", "state": state,
            "author": {"login": login, "__typename": "Bot"}}


def reply_to(id, at="2026-01-02", mine=True):
    return comment("c90", f"**Rejected:** no.\n\n<!-- answer-comments: {id} -->", at=at, mine=mine)


def thread(*comments, resolved=False):
    return {"id": "t1", "isResolved": resolved, "path": "a.py", "line": 3, "originalLine": 3,
            "comments": {"nodes": list(comments)}}


def run(*args, threads=(), comments=(), reviews=(), reason="Because."):
    """The script's result, and what it posted to GitHub, if anything."""
    with tempfile.TemporaryDirectory() as folder:
        with open(os.path.join(folder, "github.json"), "w") as f:
            json.dump({"reviewThreads": threads, "comments": comments, "reviews": reviews}, f)
        with open(os.path.join(folder, "gh"), "w") as f:
            f.write(FAKE_GH)
        os.chmod(os.path.join(folder, "gh"), 0o755)
        reason_file = os.path.join(folder, "reason.md")
        with open(reason_file, "w") as f:
            f.write(reason)
        if args[0] == "answer":
            args = (*args, reason_file)
        result = subprocess.run([sys.executable, SCRIPT, args[0], LINK, *args[1:]], capture_output=True, text=True,
                                env={**os.environ, "PATH": folder + os.pathsep + os.environ["PATH"]})
        posted = os.path.join(folder, "posted.json")
        if not os.path.exists(posted):
            return result, None
        with open(posted) as f:
            return result, json.load(f)


class Waiting(unittest.TestCase):
    def assert_waiting(self, *ids, **github):
        out = run("list", **github)[0].stdout
        self.assertEqual([line[7:] for line in out.splitlines() if line.startswith("=== id ")], list(ids), out)
        if not ids:
            self.assertIn("Nothing is waiting", out)

    def test_line_comments_general_comments_and_reviews_are_all_listed(self):
        self.assert_waiting("c1", "c2", "c3", threads=[thread(comment("c1", "Bug"))],
                            comments=[comment("c2", "Rename this")], reviews=[comment("c3", "Split this")])

    def test_answered_comments_are_done(self):
        self.assert_waiting(threads=[thread(comment("c1", "Bug"), reply_to("c1"))],
                            comments=[comment("c2", "Rename this"), reply_to("c2")])

    def test_a_reply_to_an_answer_waits_again(self):
        self.assert_waiting("c2", threads=[thread(comment("c1", "Bug"), reply_to("c1"),
                                                  comment("c2", "I disagree", at="2026-01-03"))])

    def test_a_comment_edited_after_its_answer_waits_again(self):
        self.assert_waiting("c1", comments=[comment("c1", "New finding", edited="2026-01-03"), reply_to("c1")])

    def test_someone_elses_marker_does_not_count(self):
        self.assert_waiting("c1", "c90", comments=[comment("c1", "Bug"), reply_to("c1", mine=False)])

    def test_resolved_threads_and_unsent_reviews_are_left_alone(self):
        self.assert_waiting(threads=[thread(comment("c1", "Bug"), resolved=True),
                                     thread(comment("c2", "Draft", state="PENDING"))],
                            reviews=[comment("c3", "Draft", state="PENDING")])

    def test_a_reply_after_an_accepted_answer_waits_even_though_it_was_resolved(self):
        accepted = comment("c90", "**Accepted:** fixed.\n\n<!-- answer-comments: c1 -->", at="2026-01-02", mine=True)
        self.assert_waiting(threads=[thread(comment("c1", "Bug"), accepted, resolved=True)])
        self.assert_waiting("c2", threads=[thread(comment("c1", "Bug"), accepted, comment("c2", "Still broken"),
                                                  resolved=True)])

    def test_review_summary_is_skipped_only_when_it_just_links_to_line_comments(self):
        links = f"<!-- llm-review -->\n**LLM review**\n\n- [Bug]({LINK}#discussion_r1)"
        self.assert_waiting("c2", comments=[comment("c1", links), comment("c2", links + "\n- Delete `scratch.js`")])


class Answer(unittest.TestCase):
    def test_line_comment_gets_the_decision_and_reason_in_its_thread(self):
        _, posted = run("answer", "c1", "rejected", threads=[thread(comment("c1", "Bug"))])
        self.assertEqual(posted["path"], "repos/me/app/pulls/7/comments/1/replies")
        self.assertIn("**Rejected:** Because.", posted["body"])

    def test_only_an_accepted_answer_resolves_its_thread(self):
        for decision, resolved in (("accepted", "t1"), ("rejected", None), ("discuss", None), ("noted", None)):
            _, posted = run("answer", "c1", decision, threads=[thread(comment("c1", "Bug"))])
            self.assertEqual(posted.get("resolved"), resolved, decision)

    def test_general_comment_gets_an_answer_that_links_to_it(self):
        _, posted = run("answer", "c2", "discuss", comments=[comment("c2", "Rename this")])
        self.assertEqual(posted["path"], "repos/me/app/issues/7/comments")
        self.assertIn(f"{LINK}#c2", posted["body"])
        self.assertIn("**Needs discussion:** Because.", posted["body"])

    def test_a_posted_answer_marks_its_comment_done(self):
        bug = comment("c1", "Bug")
        _, posted = run("answer", "c1", "accepted", threads=[thread(bug)])
        reply = comment("c2", posted["body"], at="2026-01-02", mine=True)
        self.assertIn("Nothing is waiting", run("list", threads=[thread(bug, reply)])[0].stdout)

    def test_nothing_is_posted_without_a_reason_or_after_a_newer_reply(self):
        bug = comment("c1", "Bug")
        for github in ({"threads": [thread(bug)], "reason": " \n"}, {"threads": [thread(bug, comment("c2", "Wait"))]}):
            result, posted = run("answer", "c1", "rejected", **github)
            self.assertNotEqual(result.returncode, 0)
            self.assertIsNone(posted)


if __name__ == "__main__":
    unittest.main()
