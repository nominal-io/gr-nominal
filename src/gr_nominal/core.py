"""Core of the Nominal sink: timestamps, decimation, credentials, asset and run creation, and upload.

This file has no GNU Radio dependency and no imports from the rest of the package, so
``tools/make_epy.py`` can paste it unchanged into the single-file Embedded Python Block.
"""

import builtins
import json
import os
import sys
import threading
import time
from datetime import datetime, timezone

import numpy as np

DEFAULT_BASE_URL = "https://api.gov.nominal.io/api"
DEFAULT_SCOPE = "gnuradio"  # data scope name of the dataset inside an asset
MAX_POINTS_PER_REQUEST = 50_000  # Nominal advises at most 50k points per JSON write request
MAX_BUFFERED_POINTS = 2_000_000  # the JSON path drops its oldest points beyond this

IN_BROWSER = sys.platform == "emscripten"

# Embedded Python Blocks each load their own copy of this file. State that sinks in one flowgraph must share
# (the created asset and run, and the default asset name) lives on ``builtins`` so every copy sees the same one.
_SHARED = getattr(builtins, "_nominal_sink_shared", None)
if _SHARED is None:
    _SHARED = builtins._nominal_sink_shared = {
        "sessions": {},
        "lock": threading.Lock(),
        "tag": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
    }
_PROCESS_TAG = _SHARED["tag"]


def _log(message):
    print(f"[nominal sink] {message}", flush=True)


# --- credentials -----------------------------------------------------------------------------


def resolve_credentials(token="", base_url="", profile=""):
    """Find the API token and base URL.

    The token comes from, in order: the ``token`` argument, the ``NOMINAL_TOKEN`` environment variable,
    and a Nominal profile from ``~/.config/nominal/config.yml`` (needs the ``nominal`` package). The base URL
    comes from the argument, ``NOMINAL_BASE_URL``, the profile, then the default.

    Args:
        token (str): Explicit API token. Blank to look elsewhere.
        base_url (str): Explicit REST API base URL ending in ``/api``. Blank to look elsewhere.
        profile (str): Name of the Nominal profile to use. Blank for the active profile.

    Returns:
        tuple[str, str]: The token, without a ``Bearer`` prefix, and the base URL.

    Raises:
        RuntimeError: If no token is found.
    """
    why = ""
    token = str(token).strip()
    base_url = str(base_url).strip()
    if token.startswith("Bearer "):
        token = token[len("Bearer "):]
    token = token or os.environ.get("NOMINAL_TOKEN", "").strip()
    base_url = base_url or os.environ.get("NOMINAL_BASE_URL", "").strip()
    if not token and not IN_BROWSER:
        try:
            from nominal.config import get_client

            clients = get_client(profile or None)._clients
            token = clients.auth_header.removeprefix("Bearer ")
            base_url = base_url or clients.api_base_url
        except ImportError as e:
            why = f" The nominal package could not be imported ({e})."
        except Exception as e:  # missing or invalid profile
            raise RuntimeError(f"Could not load the Nominal profile: {e}") from e
    if not token:
        raise RuntimeError(
            "No Nominal token. Set the token parameter, set NOMINAL_TOKEN, or create a profile with "
            "'pip install nominal' and 'nom config profile add'." + why
        )
    return token, base_url or DEFAULT_BASE_URL


# --- asset, dataset and run ------------------------------------------------------------------

_SESSIONS = _SHARED["sessions"]  # one asset and run per process, shared by every sink in a flowgraph
_SESSIONS_LOCK = _SHARED["lock"]


class _Session:
    def __init__(self, client, asset, dataset_rid):
        self.client = client
        self.asset = asset
        self.dataset_rid = dataset_rid
        self.run = None
        self.run_start_ns = None
        self.run_end_ns = None
        self.users = 0


def _open_session(token, base_url, dataset_rid, asset_rid, asset_name, profile):
    """Return the shared session, creating the asset and dataset when none are given."""
    key = (base_url, dataset_rid, asset_rid, asset_name)
    with _SESSIONS_LOCK:
        session = _SESSIONS.get(key)
        if session is None:
            from nominal.core import NominalClient

            client = NominalClient.from_token(token, base_url)
            asset = None
            if asset_rid:
                asset = client.get_asset(asset_rid)
            elif not dataset_rid:
                asset = client.create_asset(asset_name, "Created by the GNU Radio Nominal sink")
                _log(f"created asset {asset.nominal_url}")
            if not dataset_rid:
                dataset_rid = asset.get_or_create_dataset(DEFAULT_SCOPE, name=f"{asset.name} data").rid
            session = _SESSIONS[key] = _Session(client, asset, dataset_rid)
        session.users += 1
        return session


def _ensure_run(session, run_rid, run_name, start_ns):
    """Create the run on the first data, or attach to an existing one. No run without an asset."""
    with _SESSIONS_LOCK:
        if session.run is not None or session.asset is None:
            return
        if run_rid:
            session.run = session.client.get_run(run_rid)
            return
        session.run_start_ns = start_ns
        session.run = session.client.create_run(run_name, start_ns, None, assets=[session.asset])
        _log(f"created run {session.run.nominal_url}")


def _close_run(session, run_rid, end_ns):
    with _SESSIONS_LOCK:
        session.users -= 1
        session.run_end_ns = max(end_ns, session.run_end_ns or 0)
        if session.users == 0 and session.run is not None and not run_rid:
            session.run.update(end=session.run_end_ns)


# --- transports ------------------------------------------------------------------------------


def _post(url, headers, body):
    """POST a JSON body and return the HTTP status.

    Uses synchronous XMLHttpRequest inside a browser worker (GNU Radio World runs Python in Pyodide)
    and urllib everywhere else.
    """
    try:
        from js import XMLHttpRequest  # only importable under Pyodide
    except ImportError:
        import urllib.error
        import urllib.request

        if not url.lower().startswith(("https://", "http://")):  # urllib would also open file: and ftp: URLs
            raise ValueError(f"Base URL must start with http:// or https://, got {url!r}")
        req = urllib.request.Request(url, data=body.encode(), headers=headers, method="POST")
        try:
            # nosemgrep: python.lang.security.audit.dynamic-urllib-use-detected.dynamic-urllib-use-detected
            with urllib.request.urlopen(req, timeout=30) as resp:
                return resp.status
        except urllib.error.HTTPError as e:
            return e.code
    xhr = XMLHttpRequest.new()
    xhr.open("POST", url, False)
    for key, value in headers.items():
        xhr.setRequestHeader(key, value)
    xhr.send(body)
    return int(xhr.status)


def build_request(dataset_rid, channels, timestamps_ns, tags):
    """Build the JSON body for ``POST /storage/writer/v1``.

    Args:
        dataset_rid (str): Resource identifier of the target dataset.
        channels (dict[str, numpy.ndarray]): Channel name to float values.
        timestamps_ns (numpy.ndarray): Integer nanoseconds since the Unix epoch, one per value.
        tags (dict[str, str]): Tags applied to every channel.

    Returns:
        dict: Request body, ready for ``json.dumps``.
    """
    stamps = [{"seconds": int(t // 1_000_000_000), "nanos": int(t % 1_000_000_000)} for t in timestamps_ns.tolist()]
    batches = []
    for name, values in channels.items():
        points = [{"timestamp": s, "value": v} for s, v in zip(stamps, values.tolist())]
        batches.append({"channel": name, "tags": tags, "points": {"type": "double", "double": points}})
    return {"batches": batches, "dataSourceRid": dataset_rid}


class _HttpTransport:
    """Buffers points and posts them as JSON. Works everywhere, including the browser."""

    def __init__(self, token, base_url, dataset_rid, tags, flush_secs):
        self._headers = {"Content-Type": "application/json", "Authorization": "Bearer " + token}
        self._url = base_url.rstrip("/") + "/storage/writer/v1"
        self._rid, self._tags, self._flush_secs = dataset_rid, tags, float(flush_secs)
        self._ts, self._vals, self._pending = [], {}, 0
        self._last_flush = time.monotonic()
        self.sent = self.failed = 0

    def write(self, ts, channels):
        ok = np.ones(len(ts), dtype=bool)
        for values in channels.values():
            ok &= np.isfinite(values)  # JSON cannot carry NaN or inf
        self._ts.append(ts[ok])
        for name, values in channels.items():
            self._vals.setdefault(name, []).append(np.asarray(values[ok], dtype=np.float64))
        self._pending += int(ok.sum())
        while self._pending > MAX_BUFFERED_POINTS and len(self._ts) > 1:
            self._pending -= len(self._ts.pop(0))
            for chunks in self._vals.values():
                chunks.pop(0)
            self.failed += 1
        if self._pending and time.monotonic() - self._last_flush >= self._flush_secs:
            self.flush()

    def flush(self):
        self._last_flush = time.monotonic()
        if not self._pending:
            return
        ts = np.concatenate(self._ts)
        vals = {name: np.concatenate(chunks) for name, chunks in self._vals.items()}
        self._ts, self._vals, self._pending = [], {}, 0
        for lo in range(0, len(ts), MAX_POINTS_PER_REQUEST):
            hi = lo + MAX_POINTS_PER_REQUEST
            body = build_request(self._rid, {k: v[lo:hi] for k, v in vals.items()}, ts[lo:hi], self._tags)
            self._send(body, len(ts[lo:hi]))

    def _send(self, body, count):
        try:
            status = _post(self._url, self._headers, json.dumps(body))
        except Exception as e:  # network or CORS failure
            status = f"error: {e}"
        if status in (200, 204):
            self.sent += count
            _log(f"sent {count} points ({self.sent} total)")
        else:
            self.failed += count
            _log(f"write failed, status {status} ({self.failed} points dropped)")

    def close(self):
        self.flush()


class _RustTransport:
    """Hands numpy arrays to the ``nominal-streaming`` library, which batches and uploads on its own threads."""

    def __init__(self, token, base_url, dataset_rid, tags, fallback_file):
        import pathlib

        from nominal_streaming import NominalDatasetStream, PyNominalStreamOpts

        opts = PyNominalStreamOpts(base_api_url=base_url)
        stream = NominalDatasetStream(token, opts).with_core_consumer(dataset_rid)
        if fallback_file:
            stream = stream.with_file_fallback(pathlib.Path(fallback_file))
        self._stream = stream.open()
        self._tags = tags or None

    def write(self, ts, channels):
        ts = np.ascontiguousarray(ts, dtype=np.uint64)
        for name, values in channels.items():
            self._stream.enqueue_batch(name, ts, values, self._tags)

    def close(self):
        self._stream.close()


class _DryRunTransport:
    def __init__(self):
        self.count = 0
        self._last = time.monotonic()

    def write(self, ts, channels):
        self.count += len(ts)
        if time.monotonic() - self._last >= 1.0:
            self._last = time.monotonic()
            _log(f"dry run: {self.count} points x {len(channels)} channel(s) so far")

    def close(self):
        _log(f"dry run: {self.count} points x channel(s) in total, nothing sent")


def _parse_start_ns(text):
    """Convert an ISO 8601 time to nanoseconds since the Unix epoch. Naive times are UTC. Blank means now."""
    text = str(text).strip()
    if not text:
        return time.time_ns()
    when = datetime.fromisoformat(text.replace("Z", "+00:00"))
    if when.tzinfo is None:
        when = when.replace(tzinfo=timezone.utc)
    return int(when.timestamp() * 1_000_000) * 1000  # microsecond precision


def _parse_tags(text):
    """Parse ``"a=b,c=d"`` into ``{"a": "b", "c": "d"}``."""
    tags = {}
    for part in str(text).split(","):
        if "=" in part:
            key, value = part.split("=", 1)
            tags[key.strip()] = value.strip()
    return tags


class NominalWriter:
    """Turns blocks of GNU Radio samples into timestamped points in a Nominal dataset."""

    def __init__(
        self,
        is_complex=False,
        dataset_rid="",
        asset_rid="",
        run_rid="",
        asset_name="",
        run_name="",
        create_run=True,
        token="",
        profile="",
        base_url="",
        channel="gr.sample",
        samp_rate=32000.0,
        decimation=1,
        flush_secs=1.0,
        tags="",
        start_time="",
        backend="auto",
        fallback_file="",
        dry_run=False,
    ):
        """Store settings. Nothing connects until :meth:`start`.

        Example:
            ```python
            writer = NominalWriter(is_complex=True, channel="rx", samp_rate=2.4e6)
            writer.start()
            writer.process(samples)  # complex64 array
            writer.stop()
            ```

        Args:
            is_complex (bool): Input is complex IQ. Writes ``<channel>.i`` and ``<channel>.q``.
            dataset_rid (str): Dataset to write to. Blank creates an asset with a dataset, or uses ``asset_rid``.
            asset_rid (str): Existing asset. Its ``gnuradio`` dataset is used, and created if missing.
            run_rid (str): Existing run to attach to. Blank creates a run when there is an asset.
            asset_name (str): Name for a created asset. Blank names it after the start time of the flowgraph.
            run_name (str): Name for a created run. Blank uses the asset name.
            create_run (bool): Create a run covering the data.
            token (str): API token. Blank uses ``NOMINAL_TOKEN``, then a Nominal profile.
            profile (str): Nominal profile name for the token. Blank for the active profile.
            base_url (str): REST API base URL ending in ``/api``. Blank uses ``NOMINAL_BASE_URL``, then the profile.
            channel (str): Channel name.
            samp_rate (float): Input sample rate in Hz.
            decimation (int): Keep every Nth sample.
            flush_secs (float): Maximum seconds between uploads on the JSON path.
            tags (str): Channel tags as ``key=value,key=value``.
            start_time (str): ISO 8601 UTC time of the first sample. Blank uses the arrival time of the first block.
            backend (str): ``"auto"``, ``"rust"`` or ``"http"``. ``auto`` uses ``nominal-streaming`` when installed.
            fallback_file (str): Avro file for batches that fail to upload. Rust backend only.
            dry_run (bool): Compute everything but send nothing and create nothing.
        """
        self.is_complex = is_complex
        self.dataset_rid, self.asset_rid, self.run_rid = dataset_rid, asset_rid, run_rid
        self.asset_name = asset_name or f"GNU Radio {_PROCESS_TAG}"
        self.run_name = run_name or self.asset_name
        self.create_run = create_run
        self.token, self.profile, self.base_url = token, profile, base_url
        self.channel, self.samp_rate, self.decimation = channel, samp_rate, decimation
        self.flush_secs, self.tags, self.start_time = flush_secs, tags, start_time
        self.backend, self.fallback_file, self.dry_run = backend, fallback_file, dry_run
        self._transport = self._session = None
        self._error = None
        self._last_warning = 0.0
        self._t0_ns = None
        self._seen = 0

    def start(self):
        """Resolve credentials, create the asset if needed, and open the connection.

        A failure is printed and the sink then discards its input. Raising here would hang the flowgraph.
        """
        try:
            self._start()
        except Exception as e:
            self._error = f"{type(e).__name__}: {e}"
            _log(f"DISABLED, data is being discarded: {self._error}")

    def _start(self):
        if self.dry_run:
            self._transport = _DryRunTransport()
            return
        token, base_url = resolve_credentials(self.token, self.base_url, self.profile)
        dataset_rid = str(self.dataset_rid).strip()
        backend = self.backend
        if backend == "auto":
            backend = "http" if IN_BROWSER else "rust"
        if not dataset_rid or self.asset_rid:
            if IN_BROWSER:
                raise RuntimeError("Creating assets and runs needs desktop GNU Radio. Set dataset_rid.")
            self._session = _open_session(token, base_url, dataset_rid, self.asset_rid, self.asset_name, self.profile)
            dataset_rid = self._session.dataset_rid
        tags = _parse_tags(self.tags)
        if backend == "rust":
            try:
                self._transport = _RustTransport(token, base_url, dataset_rid, tags, self.fallback_file)
            except ImportError:
                if self.backend == "rust":
                    raise RuntimeError("backend is 'rust' but 'nominal-streaming' is not installed")
                backend = "http"
        if backend == "http":
            self._transport = _HttpTransport(token, base_url, dataset_rid, tags, self.flush_secs)
        _log(f"streaming '{self.channel}' to {dataset_rid} with the {backend} backend")

    def process(self, data):
        """Timestamp one block of samples and hand it to the transport.

        Args:
            data (numpy.ndarray): float32 or complex64 samples.
        """
        n = len(data)
        if self._error is not None:
            if time.monotonic() - self._last_warning > 10:
                self._last_warning = time.monotonic()
                _log(f"DISABLED, data is being discarded: {self._error}")
            return
        if self._t0_ns is None:
            self._t0_ns = _parse_start_ns(self.start_time)
            if self._session is not None and self.create_run:
                _ensure_run(self._session, self.run_rid, self.run_name, self._t0_ns)
        dec = max(1, int(self.decimation))
        start = (-self._seen) % dec  # keeps decimation phase across calls
        keep = data[start::dec]
        if len(keep):
            index = self._seen + start + dec * np.arange(len(keep), dtype=np.float64)
            ts = self._t0_ns + np.round(index * (1e9 / float(self.samp_rate))).astype(np.int64)
            if self.is_complex:
                channels = {self.channel + ".i": keep.real, self.channel + ".q": keep.imag}
            else:
                channels = {self.channel: keep}
            self._transport.write(ts, channels)
        self._seen += n

    def stop(self):
        """Flush, close the connection and set the run's end time."""
        if self._transport is not None:
            self._transport.close()
            self._transport = None
        if self._session is not None and self._t0_ns is not None:
            end_ns = self._t0_ns + int(self._seen * 1e9 / float(self.samp_rate))
            _close_run(self._session, self.run_rid, end_ns)
            self._session = None
