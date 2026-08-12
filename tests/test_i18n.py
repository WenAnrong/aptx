"""i18n 检测与文案一致性测试。"""

import os
import unittest
from unittest import mock

from aptx import i18n


class DetectLangTest(unittest.TestCase):
    def test_zh(self):
        with mock.patch.dict(os.environ, {"LANG": "zh_CN.UTF-8"}):
            self.assertEqual(i18n.detect_lang(), "zh")

    def test_en(self):
        with mock.patch.dict(os.environ, {"LANG": "en_US.UTF-8"}):
            self.assertEqual(i18n.detect_lang(), "en")

    def test_lc_all_precedence(self):
        with mock.patch.dict(
            os.environ, {"LC_ALL": "zh_CN.UTF-8", "LANG": "en_US.UTF-8"}
        ):
            self.assertEqual(i18n.detect_lang(), "zh")

    def test_zh_short(self):
        with mock.patch.dict(os.environ, {"LANG": "zh"}):
            self.assertEqual(i18n.detect_lang(), "zh")

    def test_default_en(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertEqual(i18n.detect_lang(), "en")

    def test_msg_keys_match(self):
        self.assertEqual(set(i18n.MSG["zh"]), set(i18n.MSG["en"]))


if __name__ == "__main__":
    unittest.main()
