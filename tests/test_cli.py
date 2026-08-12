"""CLI 分发与透传测试。"""

import io
import unittest
from contextlib import redirect_stdout
from unittest import mock

from aptx import cli


class CliTest(unittest.TestCase):
    def test_help(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = cli.main(["--help"])
        self.assertEqual(rc, 0)
        self.assertIn("aptx", buf.getvalue())

    def test_help_short(self):
        self.assertEqual(cli.main(["-h"]), 0)

    def test_version(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = cli.main(["--version"])
        self.assertEqual(rc, 0)
        self.assertIn("aptx", buf.getvalue())

    def test_no_args_prints_help(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = cli.main([])
        self.assertEqual(rc, 0)

    def test_transparent_search(self):
        with mock.patch("aptx.cli.subprocess.call", return_value=0) as call:
            rc = cli.main(["search", "editor"])
        call.assert_called_once_with(["apt", "search", "editor"])
        self.assertEqual(rc, 0)

    def test_transparent_returns_rc(self):
        with mock.patch("aptx.cli.subprocess.call", return_value=42):
            self.assertEqual(cli.main(["show", "vim"]), 42)

    def test_transparent_unknown_cmd(self):
        with mock.patch("aptx.cli.subprocess.call", return_value=0):
            rc = cli.main(["upgrade", "-y"])
        self.assertEqual(rc, 0)

    def test_install_requires_root(self):
        with mock.patch("aptx.core.os.geteuid", return_value=1000):
            with self.assertRaises(SystemExit) as cm:
                cli.main(["install", "vim"])
        self.assertEqual(cm.exception.code, 1)

    def test_install_without_args_usage(self):
        buf = io.StringIO()
        with mock.patch("aptx.core.os.geteuid", return_value=0), redirect_stdout(buf):
            rc = cli.main(["install"])
        self.assertEqual(rc, 2)


if __name__ == "__main__":
    unittest.main()
