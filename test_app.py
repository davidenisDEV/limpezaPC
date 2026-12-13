import hashlib
import os
import tempfile
import time
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

import backend as b


class Tests(unittest.TestCase):
    def setUp(self):
        sandbox = tempfile.TemporaryDirectory()
        self.addCleanup(sandbox.cleanup)
        self.root = Path(sandbox.name).resolve() / "Temp"
        self.root.mkdir()
        self.file = self.root / "old.tmp"
        self.file.write_bytes(b"data")
        self.now = time.time() + 10 * b.WEEK
        token = patch("backend.elevated", return_value=False)
        token.start()
        self.addCleanup(token.stop)

    def test_preview(self):
        (self.root / "keep.txt").touch()
        (self.root / "folder.tmp").mkdir()
        (self.root / "folder.tmp/nested.tmp").touch()
        self.assertFalse(b.discover(self.root))
        self.assertEqual([c.name for c in b.discover(self.root, self.now)], ["old.tmp"])

    def test_no_traversal(self):
        from dataclasses import replace

        snap = b.discover(self.root, self.now)[0]
        target = self.root.parent / "outside.tmp"
        target.touch()
        b.clean(self.root, [replace(snap, name="../outside.tmp")])
        self.assertTrue(target.exists())
        with self.assertRaises(ValueError):
            b.discover(self.root.parent)

    def test_changed(self):
        candidates = b.discover(self.root, self.now)
        self.file.write_bytes(b"changed")
        with patch("backend.time.time", return_value=self.now):
            b.clean(self.root, candidates)
        self.assertTrue(self.file.exists())

    def test_selected_only(self):
        candidates = b.discover(self.root, self.now)
        keep = self.root / "other.tmp"
        keep.touch()
        with patch("backend.time.time", return_value=self.now):
            b.clean(self.root, candidates)
        self.assertFalse(self.file.exists())
        self.assertTrue(keep.exists())

    def test_links(self):
        os.link(self.file, self.root / "linked.tmp")
        self.assertFalse(b.discover(self.root, self.now))

    def test_backup(self):
        dest = self.root.parent / "a.zip"
        b.backup(self.root, dest)
        with zipfile.ZipFile(dest) as z:
            self.assertEqual(z.read("old.tmp"), self.file.read_bytes())
        with self.assertRaises(FileExistsError):
            b.backup(self.root, dest)
        with self.assertRaises(ValueError):
            b.backup(self.root, self.root / "nested.zip")

    def test_digest(self):
        self.assertEqual(b.sha256(self.file), hashlib.sha256(b"data").hexdigest())

    def test_defender(self):
        self.assertIn("Inativa", b.describe({"av": False, "active": []}))
        self.assertIn("Teste", b.describe({"active": ["Teste"]}))
        with self.assertRaises(TypeError):
            b.describe({})

    def test_process(self):
        self.assertIn(os.getpid(), [row[1] for row in b.processes()])

    @unittest.skipUnless(
        os.name == "nt" or os.environ.get("DISPLAY"), "Requires display"
    )
    def test_window(self):
        from main import App

        app = App()
        try:
            for page in app.pages:
                app.show(page)
                app.update()
            app.preview(b.discover(self.root, self.now))
            self.assertEqual(len(app.files.get_children()), 1)
        finally:
            app.destroy()
