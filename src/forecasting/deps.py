"""Preflight checks for optional TimesFM forecast dependencies."""

from __future__ import annotations

import sys


def forecast_deps_error() -> str | None:
    """Return a user-facing error message, or None if deps look usable."""
    if sys.version_info < (3, 11):
        return (
            f"TimesFM requires Python 3.11+ (current: {sys.version.split()[0]}).\n"
            "From the project root:\n"
            "  uv python install 3.11\n"
            "  uv sync --extra forecast"
        )

    try:
        import torch  # noqa: F401
    except ImportError:
        return (
            "PyTorch is not installed.\n"
            "From the project root:\n"
            "  uv sync --extra forecast"
        )

    try:
        import timesfm  # noqa: F401
    except ImportError:
        return (
            "timesfm is not installed.\n"
            "From the project root:\n"
            "  uv sync --extra forecast"
        )

    if not hasattr(timesfm, "TimesFM_2p5_200M_torch"):
        return (
            "Installed timesfm package is too old for TimesFM 2.5.\n"
            "From the project root:\n"
            "  uv sync --extra forecast"
        )

    return None
