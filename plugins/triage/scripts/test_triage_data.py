import json
import os
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timezone

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "triage-data.py")


def triage(branch_line, checked_out):
    """The script's output for one session with this footer and these checked-out branches."""
    with tempfile.TemporaryDirectory() as home:
        folder = os.path.join(home, ".claude", "projects", "p")
        os.makedirs(folder)
        now = datetime.now(timezone.utc).isoformat()
        with open(os.path.join(folder, "abc.jsonl"), "w") as f:
            for branch in checked_out:
                f.write(json.dumps({"type": "assistant", "cwd": home, "gitBranch": branch, "timestamp": now,
                                    "message": {"content": f"Done.\n\n{branch_line}\n\nFEATURE: Add login"}}) + "\n")
        out = subprocess.run([sys.executable, SCRIPT], env={**os.environ, "HOME": home}, capture_output=True, text=True, check=True)
        return out.stdout


class ScreenshotsBranch(unittest.TestCase):
    def test_skipped_when_first_in_the_footer(self):
        self.assertIn("--- branch add-login\n", triage("BRANCH: pr-screenshots, add-login", ["main"]))

    def test_skipped_when_last_checked_out(self):
        self.assertIn("--- branch add-login\n", triage("", ["add-login", "pr-screenshots"]))


if __name__ == "__main__":
    unittest.main()
