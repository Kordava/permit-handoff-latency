"""Check handoff calculations on a second set of synthetic timelines."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipapp

ROOT = Path(__file__).resolve().parents[1]


class HandoffTest(unittest.TestCase):
    """Verify valid timestamps and excluded intervals through the executable."""

    def test_sender_and_receiver_boundaries(self):
        """Use the last sender and reject an early receiver even after a later repeat."""
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            app, source = home / "handoff", home / "events.csv"
            zipapp.create_archive(ROOT / "src", app, interpreter=sys.executable)
            source.write_text(
                "permit,stage,milliseconds\nX,issue,23\nX,review,14\nX,intake,10\nX,intake,11\n"
                "Y,review,15\nY,intake,17\nY,review,30\nY,issue,30\nZ,intake,50\n")
            output = subprocess.check_output([app, source], cwd=home, text=True, timeout=5)
        by_pair = json.loads(output)
        first = by_pair["intake->review"]
        self.assertEqual(first["by_permit"],
                         {"X": {"ms": 3}, "Y": {"reason": "negative interval"},
                          "Z": {"reason": "missing timestamp"}})
        self.assertEqual((first["valid"], first["excluded"], first["mean_ms"]), (1, 2, 3))
        second = by_pair["review->issue"]
        self.assertEqual(second["by_permit"]["Y"], {"ms": 0})
        self.assertEqual((second["valid"], second["excluded"], second["mean_ms"]), (2, 1, 4.5))
