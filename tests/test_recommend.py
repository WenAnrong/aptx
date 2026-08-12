"""推荐算法测试：debtags 排序、section 回退、空结果。"""

import os
import shutil
import sqlite3
import tempfile
import unittest

from aptx import cache
from aptx import recommend


class RecommendTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.db = os.path.join(self.dir, "cache.db")
        self.tags = os.path.join(self.dir, "pkg-tags")
        cache.init_db(self.db)
        conn = sqlite3.connect(self.db)
        rows = [
            ("vim", "powerful editor", "editors", 0, "optional", 0),
            ("nano", "small editor", "editors", 0, "optional", 0),
            ("emacs", "big editor", "editors", 0, "optional", 0),
            ("gedit", "gui editor", "editors", 0, "optional", 0),
        ]
        conn.executemany(
            "INSERT INTO packages(name, desc_short, section, installed, priority, "
            "essential) VALUES (?, ?, ?, ?, ?, ?)",
            rows,
        )
        conn.commit()
        conn.close()
        with open(self.tags, "w", encoding="utf-8") as f:
            f.write("vim\tuse::editor, role::program, works-with::text\n")
            f.write("nano\tuse::editor, role::program, works-with::text\n")
            f.write("emacs\tuse::editor, works-with::text\n")
            f.write("gedit\tuse::editor, uitoolkit::gtk\n")

    def tearDown(self):
        shutil.rmtree(self.dir)

    def test_tag_overlap_ranking(self):
        recs = recommend.get_recommendations(
            "vim", 3, tags_path=self.tags, db=self.db
        )
        names = [r["name"] for r in recs]
        # nano 与 vim 重叠 2 个标签，应排第一
        self.assertEqual(names[0], "nano")
        self.assertNotIn("vim", names)
        self.assertEqual(len(names), 3)

    def test_section_fallback_when_no_tags_file(self):
        recs = recommend.get_recommendations(
            "vim", 2, tags_path=self.db + ".nope", db=self.db
        )
        self.assertEqual(len(recs), 2)
        self.assertNotIn("vim", [r["name"] for r in recs])

    def test_missing_target_returns_empty(self):
        recs = recommend.get_recommendations(
            "missing", 3, tags_path=self.tags, db=self.db
        )
        self.assertEqual(recs, [])

    def test_load_tags_missing_file(self):
        self.assertEqual(recommend._load_tags(self.db + ".nope"), {})


if __name__ == "__main__":
    unittest.main()
