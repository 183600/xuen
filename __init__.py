"""xuen —— 随机灵感词驱动的外部 agent 研究者模拟循环（TUI）。"""
__version__ = "0.3.0"
import os as _os

__path__.append(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "xuen"))
from xuen.cli import main  # noqa: F401
