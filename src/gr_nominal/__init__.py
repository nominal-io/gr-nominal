"""Nominal Sink block for GNU Radio."""

from pathlib import Path

__all__ = ["grc_path"]


def grc_path():
    """Directory with the GNU Radio Companion block definition.

    Returns:
        str: Path to add to ``GRC_BLOCKS_PATH``.
    """
    return str(Path(__file__).parent / "grc")


try:
    from .block import nominal_sink  # needs GNU Radio

    __all__.append("nominal_sink")
except ModuleNotFoundError:
    pass
