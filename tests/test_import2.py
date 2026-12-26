import sys
import os

repo_root = os.path.abspath(os.path.dirname(__file__).rsplit('tests', 1)[0])
print('repo_root:', repo_root)
if repo_root not in sys.path:
    sys.path.insert(0, repo_root)
print('sys.path[0]:', sys.path[0])
from ..xuen.xuen import main
print('main imported successfully')
