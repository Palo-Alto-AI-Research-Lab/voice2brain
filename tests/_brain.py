"""Test isolation shared by the suite (not a test itself).

ingest.py and search.py read V2B_BRAIN once, at import time. This module points
that at a throwaway directory *before* importing them, and removes OPENAI_API_KEY
so nothing can reach the network. Each test then gets its own empty brain through
BrainCase, so no test ever reads or writes a real brain/ folder.
"""
import atexit
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ.pop("OPENAI_API_KEY", None)
_IMPORT_DIR = tempfile.TemporaryDirectory(prefix="v2b-import-")
atexit.register(_IMPORT_DIR.cleanup)
os.environ["V2B_BRAIN"] = _IMPORT_DIR.name
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import ingest  # noqa: E402
import search  # noqa: E402


class BrainCase(unittest.TestCase):
    """Gives every test a fresh, empty brain and no API key."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="v2b-test-")
        self.addCleanup(tmp.cleanup)
        self.brain = Path(tmp.name)
        self.notes = self.brain / "notes"
        patches = [
            mock.patch.object(ingest, "BRAIN", self.brain),
            mock.patch.object(ingest, "NOTES", self.notes),
            mock.patch.object(ingest, "INDEX", self.brain / ".index"),
            mock.patch.object(search, "BRAIN", self.brain),
            mock.patch.object(search, "DB", self.brain / ".index" / "brain.db"),
            mock.patch.dict(os.environ, {"V2B_SUMMARY": "off"}),
        ]
        for p in patches:
            p.start()
            self.addCleanup(p.stop)
        os.environ.pop("OPENAI_API_KEY", None)

    def add_note(self, stem, body="x"):
        """Drop a bare note file in the brain (no index), return its path."""
        self.notes.mkdir(parents=True, exist_ok=True)
        path = self.notes / f"{stem}.md"
        path.write_text(body, encoding="utf-8")
        return path
