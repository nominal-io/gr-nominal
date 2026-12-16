"""Tests for the core writer against a local mock Nominal server and fake Nominal libraries."""

import http.server
import json
import sys
import threading
import types

import numpy as np
import pytest

from gr_nominal import core

received = []


class Handler(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        body = self.rfile.read(int(self.headers["Content-Length"]))
        received.append((self.path, dict(self.headers), json.loads(body)))
        self.send_response(204)
        self.end_headers()

    def log_message(self, *a):
        pass


@pytest.fixture
def server():
    received.clear()
    srv = http.server.HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_port}/api"
    srv.shutdown()


@pytest.fixture(autouse=True)
def clean(monkeypatch):
    monkeypatch.delenv("NOMINAL_TOKEN", raising=False)
    monkeypatch.delenv("NOMINAL_BASE_URL", raising=False)
    core._SESSIONS.clear()


def points(body, channel=None):
    return [p for b in body["batches"] if channel in (None, b["channel"]) for p in b["points"]["double"]]


def ns(p):
    return p["timestamp"]["seconds"] * 10**9 + p["timestamp"]["nanos"]


def test_http_posts_conjure_json(server):
    w = core.NominalWriter(dataset_rid="ri.x", token="Bearer tok", base_url=server, channel="sig", samp_rate=1000.0,
                           decimation=2, tags="a=b", backend="http")
    w.start()
    w.process(np.arange(10, dtype=np.float32))
    w.process(np.arange(10, 20, dtype=np.float32))
    w.stop()
    path, headers, body = received[0]
    assert path == "/api/storage/writer/v1" and headers["Authorization"] == "Bearer tok"
    assert body["dataSourceRid"] == "ri.x" and body["batches"][0]["tags"] == {"a": "b"}
    pts = points(body)
    assert [p["value"] for p in pts] == [float(v) for v in range(0, 20, 2)]  # phase kept across calls
    assert np.all(np.diff([ns(p) for p in pts]) == 2_000_000)


def test_iq_writes_i_and_q(server):
    w = core.NominalWriter(is_complex=True, dataset_rid="r", token="t", base_url=server, backend="http")
    w.start()
    w.process(np.array([1 + 2j, 3 + 4j], dtype=np.complex64))
    w.stop()
    chans = {b["channel"]: [p["value"] for p in b["points"]["double"]] for b in received[0][2]["batches"]}
    assert chans == {"gr.sample.i": [1.0, 3.0], "gr.sample.q": [2.0, 4.0]}


def test_start_time_sets_first_timestamp(server):
    w = core.NominalWriter(dataset_rid="r", token="t", base_url=server, samp_rate=1000.0,
                           start_time="2026-01-01T12:00:00Z", backend="http")
    w.start()
    w.process(np.zeros(3, dtype=np.float32))
    w.stop()
    assert points(received[0][2])[0]["timestamp"] == {"seconds": 1767268800, "nanos": 0}


def test_drops_nan_and_dry_run_sends_nothing(server, capsys):
    w = core.NominalWriter(dry_run=True)
    w.start()
    w.process(np.array([1.0, np.nan, 3.0], dtype=np.float32))
    w.stop()
    assert received == [] and "in total, nothing sent" in capsys.readouterr().out
    w = core.NominalWriter(dataset_rid="r", token="t", base_url=server, backend="http")
    w.start()
    w.process(np.array([1.0, np.nan, 3.0], dtype=np.float32))
    w.stop()
    assert len(points(received[0][2])) == 2


def test_http_failure_is_counted_not_raised():
    w = core.NominalWriter(dataset_rid="r", token="t", base_url="http://127.0.0.1:1/api", backend="http")
    w.start()
    w.process(np.ones(4, dtype=np.float32))
    w.stop()


# --- credentials -----------------------------------------------------------------------------


def fake_profile(monkeypatch, token="profile-token", base_url="https://api.example/api"):
    mod = types.ModuleType("nominal.config")
    clients = types.SimpleNamespace(auth_header="Bearer " + token, api_base_url=base_url)
    mod.get_client = lambda profile=None: types.SimpleNamespace(_clients=clients, profile=profile)
    monkeypatch.setitem(sys.modules, "nominal", types.ModuleType("nominal"))
    monkeypatch.setitem(sys.modules, "nominal.config", mod)


def test_token_order_explicit_then_env_then_profile(monkeypatch):
    fake_profile(monkeypatch)
    assert core.resolve_credentials("explicit", "", "") == ("explicit", core.DEFAULT_BASE_URL)
    monkeypatch.setenv("NOMINAL_TOKEN", "from-env")
    monkeypatch.setenv("NOMINAL_BASE_URL", "https://env/api")
    assert core.resolve_credentials("", "", "") == ("from-env", "https://env/api")
    monkeypatch.delenv("NOMINAL_TOKEN")
    monkeypatch.delenv("NOMINAL_BASE_URL")
    assert core.resolve_credentials("", "", "") == ("profile-token", "https://api.example/api")


def test_no_token_anywhere_raises(monkeypatch):
    monkeypatch.setitem(sys.modules, "nominal", None)  # makes 'import nominal' fail
    with pytest.raises(RuntimeError, match="No Nominal token"):
        core.resolve_credentials("", "", "")


# --- asset and run creation ------------------------------------------------------------------


class FakeRun:
    nominal_url = "https://app/run"

    def __init__(self, name, start, end, assets):
        self.name, self.start, self.end, self.assets = name, start, end, assets

    def update(self, end):
        self.end = end


class FakeAsset:
    nominal_url = "https://app/asset"

    def __init__(self, name):
        self.name = name

    def get_or_create_dataset(self, scope, name):
        return types.SimpleNamespace(rid="ri.dataset.created")


class FakeClient:
    instances = []

    def __init__(self):
        self.assets, self.runs = [], []
        FakeClient.instances.append(self)

    @classmethod
    def from_token(cls, token, base_url):
        client = cls()
        client.token, client.base_url = token, base_url
        return client

    def create_asset(self, name, description):
        self.assets.append(FakeAsset(name))
        return self.assets[-1]

    def create_run(self, name, start, end, assets):
        self.runs.append(FakeRun(name, start, end, assets))
        return self.runs[-1]


@pytest.fixture
def fake_nominal(monkeypatch, server):
    FakeClient.instances.clear()
    mod = types.ModuleType("nominal.core")
    mod.NominalClient = FakeClient
    monkeypatch.setitem(sys.modules, "nominal", types.ModuleType("nominal"))
    monkeypatch.setitem(sys.modules, "nominal.core", mod)
    return server


def test_creates_asset_dataset_and_run_when_none_given(fake_nominal):
    w = core.NominalWriter(token="t", base_url=fake_nominal, backend="http", samp_rate=1000.0,
                           start_time="2026-01-01T12:00:00Z")
    w.start()
    w.process(np.zeros(2000, dtype=np.float32))
    w.stop()
    client = FakeClient.instances[0]
    assert len(client.assets) == 1 and len(client.runs) == 1
    run = client.runs[0]
    assert run.assets == [client.assets[0]] and run.start == 1767268800 * 10**9
    assert run.end == 1767268800 * 10**9 + 2 * 10**9  # set when the stream stops
    assert received[0][2]["dataSourceRid"] == "ri.dataset.created"


def test_two_sinks_share_one_asset_and_run(fake_nominal):
    writers = [core.NominalWriter(token="t", base_url=fake_nominal, backend="http", channel=c, samp_rate=1000.0)
               for c in ("a", "b")]
    for w in writers:
        w.start()
    for w in writers:
        w.process(np.zeros(100, dtype=np.float32))
    writers[0].stop()
    assert FakeClient.instances[0].runs[0].end is None  # still open until the last sink stops
    writers[1].stop()
    assert len(FakeClient.instances) == 1 and len(FakeClient.instances[0].assets) == 1
    assert len(FakeClient.instances[0].runs) == 1 and FakeClient.instances[0].runs[0].end is not None


def test_dataset_given_creates_nothing(fake_nominal):
    w = core.NominalWriter(dataset_rid="ri.mine", token="t", base_url=fake_nominal, backend="http")
    w.start()
    w.process(np.zeros(10, dtype=np.float32))
    w.stop()
    assert FakeClient.instances == [] and received[0][2]["dataSourceRid"] == "ri.mine"


# --- desktop fast path -----------------------------------------------------------------------


def test_rust_backend_gets_numpy_arrays(monkeypatch):
    calls = []

    class Stream:
        def __init__(self, token, opts):
            self.token, self.opts = token, opts

        def with_core_consumer(self, rid):
            self.rid = rid
            return self

        def open(self):
            return self

        def enqueue_batch(self, channel, ts, values, tags):
            calls.append((channel, ts, values, tags))

        def close(self):
            calls.append("closed")

    mod = types.ModuleType("nominal_streaming")
    mod.NominalDatasetStream = Stream
    mod.PyNominalStreamOpts = lambda **kw: kw
    monkeypatch.setitem(sys.modules, "nominal_streaming", mod)
    w = core.NominalWriter(is_complex=True, dataset_rid="ri.x", token="t", base_url="https://b/api", tags="k=v",
                           samp_rate=1000.0, start_time="2026-01-01T12:00:00Z")
    w.start()
    w.process(np.array([1 + 2j, 3 + 4j], dtype=np.complex64))
    w.stop()
    (ch_i, ts, vals_i, tags), (ch_q, _, vals_q, _), closed = calls
    assert (ch_i, ch_q, closed, tags) == ("gr.sample.i", "gr.sample.q", "closed", {"k": "v"})
    assert ts.dtype == np.uint64 and list(ts) == [1767268800 * 10**9, 1767268800 * 10**9 + 10**6]
    assert list(vals_i) == [1.0, 3.0] and list(vals_q) == [2.0, 4.0]


def test_auto_falls_back_to_http_without_nominal_streaming(monkeypatch, server):
    monkeypatch.setitem(sys.modules, "nominal_streaming", None)
    w = core.NominalWriter(dataset_rid="r", token="t", base_url=server)
    w.start()
    w.process(np.ones(3, dtype=np.float32))
    w.stop()
    assert len(points(received[0][2])) == 3
    forced = core.NominalWriter(dataset_rid="r", token="t", base_url=server, backend="rust")
    forced.start()
    assert "not installed" in forced._error


# --- generated epy file ----------------------------------------------------------------------


def test_epy_file_is_in_sync_and_loads(server):
    import importlib.util
    import subprocess
    from pathlib import Path

    root = Path(__file__).parent.parent
    before = (root / "nominal_sink_epy.py").read_text()
    subprocess.run([sys.executable, str(root / "tools" / "make_epy.py")], check=True, capture_output=True)
    assert (root / "nominal_sink_epy.py").read_text() == before, "run tools/make_epy.py"
    spec = importlib.util.spec_from_file_location("epy", root / "nominal_sink_epy.py")
    epy = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(epy)
    b = epy.blk(dataset_rid="r", token="t", base_url=server, backend="http", samp_rate=1000.0)
    b.start()
    assert b.work([np.ones(5, dtype=np.float32)], []) == 5
    b.stop()
    assert len(points(received[0][2])) == 5


def test_epy_copies_share_one_session_registry():
    import importlib.util
    from pathlib import Path

    path = Path(core.__file__)
    copies = []
    for name in ("copy_a", "copy_b"):
        spec = importlib.util.spec_from_file_location(name, path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        copies.append(mod)
    assert copies[0]._SESSIONS is copies[1]._SESSIONS is core._SESSIONS
    assert copies[0]._PROCESS_TAG == copies[1]._PROCESS_TAG


def test_start_failure_disables_the_sink_instead_of_raising(monkeypatch, capsys):
    monkeypatch.setitem(sys.modules, "nominal", None)
    w = core.NominalWriter()
    w.start()  # no token anywhere
    w.process(np.ones(10, dtype=np.float32))
    w.stop()
    out = capsys.readouterr().out
    assert "DISABLED" in out and "No Nominal token" in out


def test_non_http_base_url_is_rejected(capsys):
    w = core.NominalWriter(dataset_rid="r", token="t", base_url="file:///etc", backend="http")
    w.start()
    w.process(np.ones(3, dtype=np.float32))
    w.stop()  # the post fails and is counted, nothing is read from disk
    assert "http:// or https://" in capsys.readouterr().out
