import _pytest._code.code as _code
import _pytest.config as _config
import _pytest.python as _python

_origin_filter_traceback = _code.filter_traceback


def filter_traceback(entry):
    try:
        return _origin_filter_traceback(entry)
    except NotImplementedError:
        return True


_code.filter_traceback = filter_traceback
_python.filter_traceback = filter_traceback
_config.filter_traceback = filter_traceback
