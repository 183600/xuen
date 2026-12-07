from xuen.config import _config_dict_to_obj

raw = {'workspace': 2024}
try:
    cfg = _config_dict_to_obj(raw)
    print('No error raised')
