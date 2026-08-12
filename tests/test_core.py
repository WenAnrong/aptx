"""core._commit 的回归测试：确保传入的进度类正确（apt.progress.base.InstallProgress）。"""

import unittest
from unittest import mock

from apt.progress.base import InstallProgress
from apt.progress.text import AcquireProgress

from aptx import core


class CommitTest(unittest.TestCase):
    def test_commit_passes_valid_progress_objects(self):
        fake_cache = mock.Mock()
        core._commit(fake_cache)  # type: ignore[arg-type]
        args = fake_cache.commit.call_args[0]
        self.assertEqual(len(args), 2)
        self.assertIsInstance(args[0], AcquireProgress)
        self.assertIsInstance(args[1], InstallProgress)


if __name__ == "__main__":
    unittest.main()
