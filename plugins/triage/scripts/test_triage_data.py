import json
import os
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "triage-data.py")


def git(cwd, *args):
    subprocess.run(["git", "-C", cwd, "-c", "user.name=t", "-c", "user.email=t@t", *args], check=True, capture_output=True)


class Triage(unittest.TestCase):
    """Runs the script against a made-up home folder, with a stand-in for gh."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.top = os.path.realpath(tmp.name)
        self.home = os.path.join(self.top, "home")
        self.bin = os.path.join(self.top, "bin")
        os.makedirs(os.path.join(self.home, ".claude", "projects", "p"))
        os.makedirs(os.path.join(self.home, ".claude", "sessions"))
        os.makedirs(self.bin)
        with open(os.path.join(self.bin, "gh"), "w") as f:
            f.write(f"#!{sys.executable}\nimport os, sys\n"
                    "name = 'prs-open.json' if sys.argv[sys.argv.index('--state') + 1] == 'open' else 'prs.json'\n"
                    "print(open(name).read() if os.path.exists(name) else '[]')\n")
        os.chmod(os.path.join(self.bin, "gh"), 0o755)

    def repo(self, name, prs=(), top=None):
        path = os.path.join(top or self.home, name)
        os.makedirs(path)
        git(path, "init", "-b", "main")
        git(path, "commit", "--allow-empty", "-m", "first")
        git(path, "update-ref", "refs/remotes/origin/main", "main")
        git(path, "symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/main")
        with open(os.path.join(path, ".git", "info", "exclude"), "a") as f:
            f.write("prs*.json\n")
        for file, rows in (("prs.json", prs), ("prs-open.json", [p for p in prs if p["state"] == "OPEN"])):
            with open(os.path.join(path, file), "w") as f:
                json.dump(rows, f)
        return path

    def session(self, cwds, reply, branch="main", busy=False, days_old=0, id="abc"):
        when = datetime.now(timezone.utc) - timedelta(days=days_old)
        path = os.path.join(self.home, ".claude", "projects", "p", f"{id}.jsonl")
        with open(path, "w") as f:
            for cwd in cwds if isinstance(cwds, list) else [cwds]:
                f.write(json.dumps({"type": "assistant", "cwd": cwd, "gitBranch": branch, "timestamp": when.isoformat(),
                                    "message": {"content": reply}}) + "\n")
        os.utime(path, (when.timestamp(), when.timestamp()))
        if busy:
            with open(os.path.join(self.home, ".claude", "sessions", f"{id}.json"), "w") as f:
                json.dump({"pid": os.getpid(), "sessionId": id, "status": "busy"}, f)

    def run_script(self):
        env = {**os.environ, "HOME": self.home, "PATH": self.bin + os.pathsep + os.environ["PATH"]}
        return subprocess.run([sys.executable, SCRIPT], env=env, capture_output=True, text=True, check=True).stdout


def pr(number, branch, state="OPEN", draft=False):
    return {"number": number, "title": f"PR {number}", "headRefName": branch, "state": state, "isDraft": draft, "reviewDecision": "",
            "mergeable": "MERGEABLE", "url": f"https://github.com/o/r/pull/{number}", "createdAt": "2026-01-01T00:00:00Z"}


ASK = "Done.\n\nNEEDS YOUR ATTENTION\n\n1. Pick one."


class ScreenshotsBranch(Triage):
    def test_skipped_when_first_in_the_footer(self):
        self.session(self.repo("app"), "Done.\n\nBRANCH: pr-screenshots, add-login\n\nFEATURE: Add login\n\nNEEDS YOUR ATTENTION")
        self.assertIn("--- branch add-login\n", self.run_script())

    def test_skipped_when_last_checked_out(self):
        app = self.repo("app")
        self.session(app, ASK, branch="add-login")
        with open(os.path.join(self.home, ".claude", "projects", "p", "abc.jsonl"), "a") as f:
            f.write(json.dumps({"type": "assistant", "cwd": app, "gitBranch": "pr-screenshots",
                                "timestamp": datetime.now(timezone.utc).isoformat(), "message": {"content": ASK}}) + "\n")
        self.assertIn("--- branch add-login\n", self.run_script())


class OnlyRealRepos(Triage):
    def test_repo_in_a_temp_folder_is_left_out(self):
        self.session(self.repo("try", top=self.top), ASK)
        self.assertNotIn("PROJECT", self.run_script())

    def test_deleted_folder_is_left_out(self):
        self.session(os.path.join(self.home, "gone"), ASK)
        self.assertNotIn("PROJECT", self.run_script())

    def test_folder_that_is_not_a_repo_is_left_out(self):
        os.makedirs(os.path.join(self.home, "notes"))
        self.session(os.path.join(self.home, "notes"), ASK)
        self.assertNotIn("PROJECT", self.run_script())

    def test_session_that_ended_in_a_temp_folder_stays_with_its_repo(self):
        self.session([self.repo("app"), self.repo("try", top=self.top)], ASK)
        self.assertIn("PROJECT app ", self.run_script())

    def test_last_week_counts(self):
        self.session(self.repo("app"), ASK, days_old=6)
        self.assertIn("PROJECT app ", self.run_script())

    def test_older_than_a_week_does_not_count(self):
        self.session(self.repo("app"), ASK, days_old=8)
        self.assertNotIn("PROJECT", self.run_script())


class OnlyWhatNeedsAction(Triage):
    def test_nothing_to_do_hides_the_project(self):
        self.session(self.repo("app"), "All fine.")
        self.assertNotIn("PROJECT", self.run_script())

    def test_merged_pull_request_hides_the_project(self):
        self.session(self.repo("app", [pr(4, "add-login", "MERGED")]), ASK, branch="add-login")
        self.assertNotIn("PROJECT", self.run_script())

    def test_only_draft_pull_requests_hides_the_project(self):
        self.session(self.repo("app", [pr(4, "other", draft=True)]), "All fine.")
        self.assertNotIn("PROJECT", self.run_script())

    def test_running_agent_shows_the_project(self):
        self.session(self.repo("app"), "Working.", busy=True)
        self.assertIn("PROJECT app ", self.run_script())

    def test_open_pull_request_shows_the_project(self):
        self.session(self.repo("app", [pr(4, "other")]), "All fine.")
        self.assertIn("PROJECT app ", self.run_script())

    def test_session_whose_pull_request_is_open_is_shown(self):
        self.session(self.repo("app", [pr(4, "add-login")]), "All fine.", branch="add-login")
        self.assertIn("--- branch add-login\n", self.run_script())

    def test_commits_not_in_a_pull_request_show_the_project(self):
        app = self.repo("app")
        git(app, "checkout", "-b", "add-login")
        git(app, "commit", "--allow-empty", "-m", "work")
        self.session(app, "All fine.", branch="add-login")
        self.assertIn("--- branch add-login\n", self.run_script())

    def test_uncommitted_work_shows_the_project(self):
        app = self.repo("app")
        open(os.path.join(app, "new.txt"), "w").close()
        self.session(app, "All fine.")
        self.assertIn("PROJECT app ", self.run_script())


class FitsInOneMessage(Triage):
    def test_many_long_replies_still_fit(self):
        for n in range(12):
            self.session(self.repo(f"app{n:02}"), ASK + " x" * 5000, id=f"s{n}", days_old=n / 10)
        out = self.run_script()
        self.assertLess(len(out), 30000)
        for n in range(12):
            self.assertIn(f"PROJECT app{n:02} ", out)

    def test_too_many_projects_drops_the_oldest_and_says_so(self):
        for n in range(3):
            prs = [pr(i, "long-branch-name-" + "x" * 200) for i in range(60)]
            self.session(self.repo(f"app{n}", prs), "All fine.", id=f"s{n}", days_old=n)
        out = self.run_script()
        self.assertLess(len(out), 30000)
        self.assertIn("PROJECT app0 ", out)
        self.assertNotIn("PROJECT app2 ", out)
        self.assertRegex(out, r"left out line: \d older projects? left out")

    def test_one_huge_project_still_fits(self):
        self.session(self.repo("app", [pr(i, "x" * 200) for i in range(150)]), "All fine.")
        out = self.run_script()
        self.assertIn("PROJECT app ", out)
        self.assertLess(len(out), 30000)


if __name__ == "__main__":
    unittest.main()
