from xuen.config import _config_value

raw_ws = 2024
if raw_ws is not None and not isinstance(raw_ws, str):
    raise ValueError('workspace')
print('No error')
