import json
import os
import subprocess
import sys
import tempfile
import unittest

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "no-state-set-in-effect.py")

BOUNCE = """useEffect(() => {
  if (before !== doc.id) setOpen({ draft: true });
}, [doc.id]);"""


def run(tool_input):
    """The hook's exit code and stderr for one tool call."""
    out = subprocess.run([sys.executable, SCRIPT], input=json.dumps({"tool_input": tool_input}),
                         capture_output=True, text=True)
    return out.returncode, out.stderr


def on_disk(text):
    f = tempfile.NamedTemporaryFile("w", suffix=".tsx", delete=False)
    f.write(text)
    f.close()
    return f.name


class Blocks(unittest.TestCase):
    def test_effect_that_sets_state_when_it_runs(self):
        code, err = run({"file_path": "/p/Boxes.tsx", "content": BOUNCE})
        self.assertEqual(code, 2)
        self.assertIn("setOpen()", err)
        self.assertIn("// after render:", err)

    def test_layout_effect_and_each_extension(self):
        for ext in [".js", ".jsx", ".ts", ".tsx"]:
            text = "useLayoutEffect(() => {\n  setWidth(0);\n});"
            self.assertEqual(run({"file_path": "/p/a" + ext, "content": text})[0], 2, ext)

    def test_edit_that_adds_a_setter_to_an_effect(self):
        path = on_disk("useEffect(() => {\n  load();\n}, []);")
        self.assertEqual(run({"file_path": path, "old_string": "  load();", "new_string": "  setBusy(true);\n  load();"})[0], 2)

    def test_any_multiedit(self):
        path = on_disk("useEffect(() => {\n  load();\n}, []);")
        edits = [{"old_string": "useEffect", "new_string": "useEffect"}, {"old_string": "load();", "new_string": "setBusy(true);"}]
        self.assertEqual(run({"file_path": path, "edits": edits})[0], 2)


class Allows(unittest.TestCase):
    def test_setters_in_callbacks_the_effect_hands_out(self):
        text = """useEffect(() => {
  api.get(id).then((d) => setDoc(d));
  const timer = setTimeout(() => setSaved(true), 500);
  window.addEventListener('resize', function () { setWide(innerWidth > 900); });
  return () => clearTimeout(timer);
}, [id]);"""
        self.assertEqual(run({"file_path": "/p/a.tsx", "content": text}), (0, ""))

    def test_setters_outside_effects(self):
        self.assertEqual(run({"file_path": "/p/a.tsx", "content": "const toggle = () => setOpen((o) => !o);"}), (0, ""))

    def test_line_marked_after_render(self):
        text = "useLayoutEffect(() => {\n  setHeight(ref.current.offsetHeight); // after render: needs the drawn size\n});"
        self.assertEqual(run({"file_path": "/p/a.tsx", "content": text}), (0, ""))

    def test_edit_elsewhere_in_a_file_that_already_does_it(self):
        path = on_disk(BOUNCE + "\nconst a = 1;")
        self.assertEqual(run({"file_path": path, "old_string": "const a = 1;", "new_string": "const a = 2;"}), (0, ""))

    def test_other_files(self):
        self.assertEqual(run({"file_path": "/p/notes.md", "content": BOUNCE}), (0, ""))


if __name__ == "__main__":
    unittest.main()
