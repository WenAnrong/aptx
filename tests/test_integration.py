"""集成测试：用真实 apt.Cache() 重建缓存（CI 容器中以 root 运行）。"""

import os
import tempfile
import unittest

try:
    import apt
except ImportError:  # pragma: no cover
    apt = None


@unittest.skipUnless(
    apt is not None and os.environ.get("APTX_RUN_INTEGRATION") == "1",
    "requires APTX_RUN_INTEGRATION=1 and python3-apt",
)
class IntegrationTest(unittest.TestCase):
    def test_rebuild_real_cache(self):
        from aptx import cache as acache

        fd, db = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        try:
            c = apt.Cache()
            n = acache.rebuild(c, db=db)
            self.assertGreater(n, 0)
            self.assertIsNotNone(acache.get_stale_days(db=db))
            rows = acache.same_section("utils", [], 5, db=db)
            self.assertLessEqual(len(rows), 5)
        finally:
            os.unlink(db)


if __name__ == "__main__":
    unittest.main()
