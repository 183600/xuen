import pathlib
import sys

if sys.platform != "win32":

    def _win_new(cls, *args, **kwargs):
        return pathlib.PosixPath.__new__(pathlib.PosixPath, *args, **kwargs)

    pathlib.WindowsPath.__new__ = staticmethod(_win_new)
