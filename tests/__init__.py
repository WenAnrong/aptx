"""测试包：把 src 加入 sys.path 以便 import aptx。"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
