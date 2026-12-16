"""Run the block inside real GNU Radio flowgraphs against a local mock Nominal server.

Skipped when GNU Radio is not installed. Run it with the Python that has GNU Radio, for example
``/opt/homebrew/Cellar/gnuradio/*/libexec/venv/bin/python -c "import sys; sys.path[:0]=['src','tests']; \
import test_flowgraph as t; t.test_float_flowgraph(); t.test_iq_flowgraph()"``.
"""

import http.server
import json
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

try:
    import pytest

    pytest.importorskip("gnuradio.gr")
except ImportError:  # the GNU Radio venv has no pytest; run the test functions directly
    pass
import numpy as np  # noqa: E402
from gnuradio import analog, blocks, gr  # noqa: E402

import gr_nominal  # noqa: E402

received = []


class Handler(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        received.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
        self.send_response(204)
        self.end_headers()

    def log_message(self, *a):
        pass


def _run(make_source, dtype, seconds=2.5, **settings):
    received.clear()
    srv = http.server.HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    fs = 32000
    tb = gr.top_block()
    src = make_source(fs)
    thr = blocks.throttle(src.output_signature().sizeof_stream_item(0), fs)
    snk = gr_nominal.nominal_sink(dtype, dataset_rid="ri.test", token="t", backend="http",
                                  base_url=f"http://127.0.0.1:{srv.server_port}/api", samp_rate=float(fs),
                                  flush_secs=0.5, **settings)
    tb.connect(src, thr, snk)
    tb.start()
    time.sleep(seconds)
    tb.stop()
    tb.wait()
    srv.shutdown()
    out = {}
    for body in received:
        for b in body["batches"]:
            out.setdefault(b["channel"], []).extend(b["points"]["double"])
    return out


def test_float_flowgraph():
    out = _run(lambda fs: analog.sig_source_f(fs, analog.GR_SIN_WAVE, 5, 1.0), np.float32, decimation=32,
               channel="gr.sine")
    points = out["gr.sine"]
    assert len(points) > 1000 and all(abs(p["value"]) <= 1.0 for p in points)  # ~1 kHz for ~2.5 s
    t = [p["timestamp"]["seconds"] * 10**9 + p["timestamp"]["nanos"] for p in points]
    assert all(b > a for a, b in zip(t, t[1:]))


def test_iq_flowgraph():
    out = _run(lambda fs: analog.sig_source_c(fs, analog.GR_COS_WAVE, 100, 1.0), np.complex64, decimation=8,
               channel="rx")
    i, q = out["rx.i"], out["rx.q"]
    assert len(i) == len(q) > 1000
    assert all(abs(p["value"]) <= 1.0 for p in i + q)
    assert max(abs(p["value"]) for p in q) > 0.5  # a complex tone has energy in both
