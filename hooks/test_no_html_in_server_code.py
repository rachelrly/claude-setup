import json
import os
import subprocess
import sys
import unittest

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "no-html-in-server-code.py")


def run(tool_input):
    """The hook's exit code and stderr for one tool call."""
    out = subprocess.run([sys.executable, SCRIPT], input=json.dumps({"tool_input": tool_input}),
                         capture_output=True, text=True)
    return out.returncode, out.stderr


class Blocks(unittest.TestCase):
    def test_style_written_to_js(self):
        self.assertEqual(run({"file_path": "/p/app.js", "content": "x = `<STYLE>a{}</STYLE>`"}), (
            2, "HTML, CSS and browser scripts belong in .html, .css and browser module files, not in /p/app.js.\n"))

    def test_each_server_extension_and_tag(self):
        for ext, tag in [(".mjs", "<!doctype html>"), (".cjs", "<html>"), (".ts", "<head>"), (".py", "<body class=x>"), (".js", "<script src=a>")]:
            self.assertEqual(run({"file_path": "/p/app" + ext, "content": tag})[0], 2, ext)

    def test_edit_new_string(self):
        self.assertEqual(run({"file_path": "/p/app.py", "old_string": "a", "new_string": "<style>"})[0], 2)

    def test_any_multiedit_new_string(self):
        edits = [{"old_string": "a", "new_string": "b"}, {"old_string": "c", "new_string": "<script>"}]
        self.assertEqual(run({"file_path": "/p/app.ts", "edits": edits})[0], 2)


class Allows(unittest.TestCase):
    def test_same_text_in_markup_and_component_files(self):
        for ext in [".html", ".css", ".jsx", ".tsx", ".vue", ".svelte"]:
            self.assertEqual(run({"file_path": "/p/page" + ext, "content": "<style>a{}</style>"}), (0, ""), ext)

    def test_normal_js_edit(self):
        self.assertEqual(run({"file_path": "/p/app.js", "old_string": "3000", "new_string": "8080"}), (0, ""))

    def test_tags_that_only_start_alike(self):
        self.assertEqual(run({"file_path": "/p/app.js", "content": "// <header> <bodyguard> <style-guide>"}), (0, ""))


if __name__ == "__main__":
    unittest.main()
