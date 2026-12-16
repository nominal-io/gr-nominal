import sys
import types
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))
sys.path.insert(0, str(Path(__file__).parent.parent))

try:
    import gnuradio.gr  # noqa: F401
except ImportError:  # stub just enough for the block wrappers
    stub = types.ModuleType("gnuradio")

    class _SyncBlock:
        def __init__(self, *a, **k):
            pass

    stub.gr = types.SimpleNamespace(sync_block=_SyncBlock)
    sys.modules["gnuradio"] = stub
