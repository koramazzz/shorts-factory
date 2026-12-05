"""Dictionary merging shared by configuration overrides and topic variants."""


def deep_merge(base: dict, overrides: dict) -> dict:
    """A copy of base with overrides applied; nested dicts merge, everything else replaces."""
    out = dict(base)
    for key, value in overrides.items():
        out[key] = deep_merge(base[key], value) if isinstance(value, dict) and isinstance(base.get(key), dict) else value
    return out
