"""CLI 分发与透传测试。"""

import io
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest import mock

from aptx import cli


class CliTest(unittest.TestCase):
    def setUp(self):
        # 默认视为已执行过 update（缓存存在）；个别测试可覆盖此行为
        self._stale = mock.patch("aptx.cli.get_stale_days", return_value=0)
        self._stale.start()
        self.addCleanup(self._stale.stop)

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

    def test_install_passes_through_to_apt(self):
        with mock.patch("aptx.core.os.geteuid", return_value=0), mock.patch(
            "aptx.cli.subprocess.call", return_value=0
        ) as call, mock.patch("aptx.cli.prompt_recommendations") as prompt:
            rc = cli.main(["install", "vim"])
        call.assert_called_once_with(["apt", "install", "vim"])
        prompt.assert_called_once()
        self.assertEqual(rc, 0)

    def test_install_with_options_passes_target_and_options(self):
        with mock.patch("aptx.core.os.geteuid", return_value=0), mock.patch(
            "aptx.cli.subprocess.call", return_value=0
        ) as call, mock.patch("aptx.cli.prompt_recommendations") as prompt:
            rc = cli.main(["install", "-y", "vim"])
        call.assert_called_once_with(["apt", "install", "-y", "vim"])
        args = prompt.call_args[0]
        self.assertEqual(args[0], "vim")
        self.assertEqual(rc, 0)

    def test_install_simulate_skips_recommendations(self):
        with mock.patch("aptx.core.os.geteuid", return_value=0), mock.patch(
            "aptx.cli.subprocess.call", return_value=0
        ), mock.patch("aptx.cli.prompt_recommendations") as prompt:
            rc = cli.main(["install", "-s", "vim"])
        prompt.assert_not_called()
        self.assertEqual(rc, 0)

    def test_install_failure_skips_recommendations(self):
        with mock.patch("aptx.core.os.geteuid", return_value=0), mock.patch(
            "aptx.cli.subprocess.call", return_value=1
        ), mock.patch("aptx.cli.prompt_recommendations") as prompt:
            rc = cli.main(["install", "vim"])
        prompt.assert_not_called()
        self.assertEqual(rc, 1)

    def test_remove_passes_through_to_apt(self):
        with mock.patch("aptx.core.os.geteuid", return_value=0), mock.patch(
            "aptx.cli.subprocess.call", return_value=0
        ) as call, mock.patch("aptx.cli.prompt_recommendations") as prompt:
            rc = cli.main(["remove", "vim"])
        call.assert_called_once_with(["apt", "remove", "vim"])
        prompt.assert_called_once()
        self.assertEqual(rc, 0)

    def test_install_blocked_without_update(self):
        """从未 update（无缓存）→ 阻止 install，提示先 update。"""
        err = io.StringIO()
        with mock.patch("aptx.core.os.geteuid", return_value=0), mock.patch(
            "aptx.cli.get_stale_days", return_value=None
        ), mock.patch("aptx.cli.subprocess.call") as call, redirect_stderr(err):
            rc = cli.main(["install", "vim"])
        call.assert_not_called()
        self.assertEqual(rc, 1)
        self.assertIn("update", err.getvalue())

    def test_remove_blocked_without_update(self):
        err = io.StringIO()
        with mock.patch("aptx.core.os.geteuid", return_value=0), mock.patch(
            "aptx.cli.get_stale_days", return_value=None
        ), mock.patch("aptx.cli.subprocess.call") as call, redirect_stderr(err):
            rc = cli.main(["remove", "vim"])
        call.assert_not_called()
        self.assertEqual(rc, 1)

    def test_install_allowed_with_stale_cache(self):
        """缓存超过 7 天 → 只提示不阻止。"""
        with mock.patch("aptx.core.os.geteuid", return_value=0), mock.patch(
            "aptx.cli.get_stale_days", return_value=10
        ), mock.patch("aptx.cli.subprocess.call", return_value=0
        ) as call, mock.patch("aptx.cli.prompt_recommendations") as prompt:
            rc = cli.main(["install", "vim"])
        call.assert_called_once_with(["apt", "install", "vim"])
        self.assertEqual(rc, 0)


if __name__ == "__main__":
    unittest.main()
