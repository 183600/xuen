from typing import Any
def _parse_workspace(value: Any) -> str:
    """Parse workspace config value to a string.

     Args:
         value: The raw config value for workspace.

              A stripped string representing the workspace path.

     """
    if isinstance(value, (list, dict, bytes, bytearray, set, frozenset)):
         raise ValueError("workspace")
    return str(value).strip()
