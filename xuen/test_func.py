import sys
sys.path.insert(0, '.')

from config import _has_valid_expansion

cmd = 'opencode run 11230prompt_file'
print('command:', cmd)
try:
    result = _has_valid_expansion(cmd)
    print('_has_valid_expansion:', result)
except Exception as e:
    print('Exception:', e)
    import traceback
    traceback.print_exc()
