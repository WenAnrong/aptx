"""SQLite 缓存查询与重建测试（用临时 DB，不触碰系统状态）。"""

import os
import sqlite3
import tempfile
import time
import unittest

from aptx import cache


class CacheQueryTest(unittest.TestCase):
    def setUp(self):
        fd, self.db = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        cache.init_db(self.db)
        conn = sqlite3.connect(self.db)
        rows = [
            ("vim", "powerful editor", "editors", 1, "optional", 0),
            ("nano", "small editor", "editors", 0, "optional", 0),
            ("emacs", "big editor", "editors", 0, "optional", 0),
            ("bash", "shell", "shells", 0, "required", 0),
            ("coreutils", "core utils", "utils", 0, "required", 1),
        ]
        conn.executemany(
            "INSERT INTO packages(name, desc_short, section, installed, priority, "
            "essential) VALUES (?, ?, ?, ?, ?, ?)",
            rows,
        )
        conn.execute(
            "INSERT INTO meta(key, value) VALUES ('build_time', ?)",
            (str(int(time.time())),),
        )
        conn.commit()
        conn.close()

    def tearDown(self):
        os.unlink(self.db)

    def test_get_package(self):
        info = cache.get_package("vim", db=self.db)
        self.assertEqual(info["section"], "editors")
        self.assertEqual(info["installed"], 1)

    def test_get_package_missing(self):
        self.assertIsNone(cache.get_package("nope", db=self.db))

    def test_same_section_excludes_installed_and_essential(self):
        rows = cache.same_section("editors", ["emacs"], 10, db=self.db)
        names = {r["name"] for r in rows}
        # vim 已装被排除；emacs 在 exclude 里；coreutils 不同 section 且 essential
        self.assertEqual(names, {"nano"})

    def test_same_section_priority_order(self):
        rows = cache.same_section("shells", [], 10, db=self.db)
        self.assertEqual([r["name"] for r in rows], ["bash"])

    def test_get_stale_days_missing_db(self):
        self.assertIsNone(cache.get_stale_days(db=self.db + ".nope"))

    def test_get_stale_days_fresh(self):
        self.assertEqual(cache.get_stale_days(db=self.db), 0)

    def test_get_stale_days_old(self):
        conn = sqlite3.connect(self.db)
        old = int(time.time()) - 8 * 86400
        conn.execute(
            "INSERT OR REPLACE INTO meta(key, value) VALUES ('build_time', ?)",
            (str(old),),
        )
        conn.commit()
        conn.close()
        self.assertEqual(cache.get_stale_days(db=self.db), 8)


class RebuildTest(unittest.TestCase):
    class FakeVersion:
        def __init__(self, desc):
            self.summary = desc
            self.raw_description = desc
            self.description = desc
            self.priority = "optional"
            self.section = "editors"

    class FakePkg:
        def __init__(self, name, installed=False):
            self.name = name
            self.is_installed = installed
            self.essential = False
            self.candidate = RebuildTest.FakeVersion(f"desc of {name}")

    def test_rebuild_counts_and_query(self):
        fd, db = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        try:
            fake_cache = [
                RebuildTest.FakePkg("vim"),
                RebuildTest.FakePkg("nano", installed=True),
            ]
            n = cache.rebuild(fake_cache, db=db)
            self.assertEqual(n, 2)
            self.assertEqual(
                cache.get_package("vim", db=db)["desc_short"], "desc of vim"
            )
            self.assertIsNotNone(cache.get_stale_days(db=db))
            rows = cache.same_section("editors", [], 10, db=db)
            self.assertEqual([r["name"] for r in rows], ["vim"])  # nano 已装
        finally:
            os.unlink(db)

    def test_rebuild_skips_no_candidate(self):
        class NoCandidate:
            name = "ghost"
            candidate = None

        fd, db = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        try:
            n = cache.rebuild([NoCandidate()], db=db)
            self.assertEqual(n, 0)
        finally:
            os.unlink(db)


if __name__ == "__main__":
    unittest.main()
