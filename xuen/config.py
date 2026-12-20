def _normalize_bool(raw, field_name):
    """Normalize a boolean-like value from YAML."""
    if raw is None:
        return True
    if isinstance(raw, bool):
        return raw
    if isinstance(raw, int) and not isinstance(raw, bool):
        if raw in (0, 1):
            return raw in (1,)
    return raw