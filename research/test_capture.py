"""Synthetic M02.1 failures on disposable PTYs. No terminal emulator needed."""
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from research.display.capture import frame


class CaptureTest(unittest.TestCase):
    def test_interrupted_frame_releases_descriptors_without_acknowledging(self):
        original = os.openpty()
        with tempfile.TemporaryDirectory(dir=".") as temp, patch("pty.openpty", return_value=original):
            directory = Path(temp).resolve()
            with self.assertRaises((RuntimeError, OSError)):
                frame(directory, [sys.executable, "-I", "-c", "print('PUC[the')"])
            self.assertFalse((directory / "painted").exists())
            for fd in original:
                with self.assertRaises(OSError):
                    os.fstat(fd)

    def test_unavailable_host_is_a_failed_setup(self):
        with tempfile.TemporaryDirectory(dir=".") as temp:
            directory = Path(temp).resolve()
            with self.assertRaises(FileNotFoundError):
                frame(directory, [str(directory / "missing-host")])
            self.assertFalse((directory / "complete").exists())
