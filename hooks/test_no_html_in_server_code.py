import json
import os
import subprocess
import sys
import unittest

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "no-html-in-server-code.py")
SERVER_MESSAGE = "HTML, CSS and browser scripts belong in .html, .css and browser module files, not in {}.\n"
HTML_MESSAGE = "Styles belong in .css files, not inline in {}.\n"


def tag(text):
    """'<' + text. Built from parts so the hook does not block edits to this file."""
    return "<" + text


def run(tool_input):
    """The hook's exit code and stderr for one tool call."""
    out = subprocess.run([sys.executable, SCRIPT], input=json.dumps({"tool_input": tool_input}),
                         capture_output=True, text=True)
    return out.returncode, out.stderr


class ServerCode(unittest.TestCase):
    def test_blocks_style_tag_in_js(self):
        self.assertEqual(run({"file_path": "/p/app.js", "content": "x = `" + tag("STYLE>a{}") + "`"}),
                         (2, SERVER_MESSAGE.format("/p/app.js")))

    def test_blocks_each_extension_and_tag(self):
        for ext, text in [(".mjs", "!doctype html>"), (".cjs", "html>"), (".ts", "head>"), (".py", "body class=x>"), (".js", "script src=a>")]:
            self.assertEqual(run({"file_path": "/p/app" + ext, "content": tag(text)})[0], 2, ext)

    def test_blocks_style_attribute(self):
        for text in ["div style=\"color: red\">", "span class='a' STYLE = 'margin: 0'>", "p style=color:red>", "p style=${css}>"]:
            self.assertEqual(run({"file_path": "/p/app.ts", "content": "html = '" + tag(text) + "'"}),
                             (2, SERVER_MESSAGE.format("/p/app.ts")), text)

    def test_blocks_edit_new_string(self):
        self.assertEqual(run({"file_path": "/p/app.py", "old_string": "a", "new_string": tag("style>")})[0], 2)

    def test_blocks_any_multiedit_new_string(self):
        edits = [{"old_string": "a", "new_string": "b"}, {"old_string": "c", "new_string": tag("script>")}]
        self.assertEqual(run({"file_path": "/p/app.ts", "edits": edits})[0], 2)

    def test_allows_normal_edit(self):
        self.assertEqual(run({"file_path": "/p/app.js", "old_string": "3000", "new_string": "8080"}), (0, ""))

    def test_allows_tags_that_only_start_alike(self):
        self.assertEqual(run({"file_path": "/p/app.js", "content": "// " + tag("header> ") + tag("bodyguard> ") + tag("style-guide>")}), (0, ""))

    def test_allows_variable_named_style(self):
        self.assertEqual(run({"file_path": "/p/app.py", "content": "style = \"bold\"\nhtml = '" + tag("p>hi") + tag("/p>") + "'; style = \"bold\""}), (0, ""))


class Html(unittest.TestCase):
    def test_blocks_style_tag(self):
        for ext in [".html", ".htm"]:
            path = "/p/page" + ext
            self.assertEqual(run({"file_path": path, "content": tag("STYLE>a{}") + tag("/style>")}), (2, HTML_MESSAGE.format(path)))

    def test_blocks_style_attribute(self):
        self.assertEqual(run({"file_path": "/p/page.html", "old_string": "a", "new_string": tag("p style=\"color: red\">hi")}),
                         (2, HTML_MESSAGE.format("/p/page.html")))

    def test_allows_stylesheet_link_and_markup(self):
        content = tag("link rel=\"stylesheet\" href=\"a.css\">") + tag("script type=\"module\" src=\"a.js\">") + tag("p class=\"x\">hi")
        self.assertEqual(run({"file_path": "/p/page.html", "content": content}), (0, ""))


class OtherFiles(unittest.TestCase):
    def test_allows_styles_in_css_and_component_files(self):
        for ext in [".css", ".jsx", ".tsx", ".vue", ".svelte"]:
            self.assertEqual(run({"file_path": "/p/page" + ext, "content": tag("style>a{}") + tag("div style=\"x\">")}), (0, ""), ext)


if __name__ == "__main__":
    unittest.main()
