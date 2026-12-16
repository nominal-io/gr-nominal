"""Generate examples/iq_demo.grc: stream the raw IQ of a real RTL-SDR recording to Nominal with the gr-nominal block."""

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RECORDING = "recording.cu8"  # set to your own cu8 recording
START = "2026-12-14T16:37:19.515706Z"  # core:datetime in the recording's SigMF metadata
SECONDS = 2


COORD = {
    "samp_rate": (200, 12), "src": (20, 150), "throttle": (250, 150), "to_float": (480, 150), "dc": (640, 150),
    "scale": (860, 150), "deint": (20, 330), "to_complex": (250, 330), "nominal_iq": (480, 330), "spectrum": (760, 330),
}


def block(name, id_, params, x, y):
    x, y = COORD.get(name, (x, y))
    lines = [f"- name: {name}", f"  id: {id_}", "  parameters:"]
    lines += [f"    {k}: {v}" for k, v in params.items()]
    lines += ["  states:", "    bus_sink: false", "    bus_source: false", "    bus_structure: null",
              f"    coordinate: [{x}, {y}]", "    rotation: 0", "    state: true"]
    return "\n".join(lines)


com = {"affinity": "''", "alias": "''", "comment": "''", "maxoutbuf": "'0'", "minoutbuf": "'0'"}


def q(s):
    return "'\"" + s + "\"'"


blocks = [
    block("samp_rate", "variable", {"comment": "'RTL-SDR sample rate of the recording'", "value": "'2400000'"}, 200, 12),
    block("src", "blocks_file_source", {**com, "begin_tag": "pmt.PMT_NIL", "file": q(RECORDING),
          "length": f"'{2 * 2_400_000 * SECONDS}'", "offset": "'0'", "repeat": "'False'", "type": "byte", "vlen": "'1'"}, 20, 140),
    block("throttle", "blocks_throttle2", {**com, "ignoretag": "'True'", "limit": "auto", "maximum": "'0.1'",
          "samples_per_second": "samp_rate * 2", "type": "byte", "vlen": "'1'"}, 220, 140),
    block("to_float", "blocks_uchar_to_float", {**com}, 420, 140),
    block("dc", "blocks_add_const_vxx", {**com, "const": "'-127.5'", "type": "float", "vlen": "'1'"}, 580, 140),
    block("scale", "blocks_multiply_const_vxx", {**com, "const": "'1/127.5'", "type": "float", "vlen": "'1'"}, 740, 140),
    block("deint", "blocks_deinterleave", {**com, "blocksize": "'1'", "num_streams": "'2'", "type": "float", "vlen": "'1'"}, 20, 300),
    block("to_complex", "blocks_float_to_complex", {**com, "vlen": "'1'"}, 220, 300),
    block("nominal_iq", "nominal_sink", {
        "affinity": "''", "alias": "''", "asset_name": q("RTL-SDR FM band, raw IQ"), "asset_rid": q(""),
        "backend": "auto", "base_url": q(""), "channel": q("rtl.iq"), "comment": "'Leave the token and dataset empty: it uses NOMINAL_TOKEN or your profile and creates an asset and run'",
        "create_run": "'True'", "dataset_rid": q(""), "decimation": "'1'", "dry_run": "'True'", "fallback_file": q(""),
        "flush_secs": "'1.0'", "profile": q(""), "run_name": q("RTL-SDR FM band, raw IQ"), "run_rid": q(""),
        "samp_rate": "samp_rate", "start_time": q(START), "tags": q("source=rtlsdr,fc=97.0e6"), "token": q(""),
        "type": "complex"}, 440, 300),
    block("spectrum", "qtgui_freq_sink_x", {"affinity": "''", "alias": "''", "comment": "''", "autoscale": "'False'",
          "average": "'0.2'", "axislabels": "'True'", "bw": "samp_rate", "color1": "blue", "ctrlpanel": "'False'",
          "fc": "97e6", "fftsize": "'2048'", "freqhalf": "'True'", "grid": "'True'", "gui_hint": "''",
          "label": "'Power'", "label1": "'RTL-SDR 97.0 MHz center'", "legend": "'True'", "maxoutbuf": "'0'",
          "minoutbuf": "'0'", "name": "'\"\"'", "nconnections": "'1'", "showports": "'True'", "tr_chan": "'0'",
          "tr_level": "'0.0'", "tr_mode": "qtgui.TRIG_MODE_FREE", "tr_tag": "''", "type": "complex",
          "units": "dB", "update_time": "'0.10'", "width1": "'1'", "wintype": "window.WIN_BLACKMAN_hARRIS",
          "ymax": "'-20'", "ymin": "'-100'"}, 440, 440),
]
conns = ["src,throttle", "throttle,to_float", "to_float,dc", "dc,scale", "scale,deint", "to_complex,nominal_iq",
         "to_complex,spectrum"]
lines = [f"- [{c.split(',')[0]}, '0', {c.split(',')[1]}, '0']" for c in conns]
lines.insert(5, "- [deint, '0', to_complex, '0']")
lines.insert(6, "- [deint, '1', to_complex, '1']")

header = """options:
  parameters:
    author: ''
    catch_exceptions: 'True'
    category: '[GRC Hier Blocks]'
    cmake_opt: ''
    comment: ''
    copyright: ''
    description: ''
    gen_cmake: 'On'
    gen_linking: dynamic
    generate_options: qt_gui
    hier_block_src_path: '.:'
    id: iq_demo
    max_nouts: '0'
    output_language: python
    placement: (0,0)
    qt_qss_theme: ''
    realtime_scheduling: ''
    run: 'True'
    run_command: '{python} -u {filename}'
    run_options: prompt
    sizing_mode: fixed
    thread_safe_setters: ''
    title: Raw IQ to Nominal
    window_size: ''
  states:
    bus_sink: false
    bus_source: false
    bus_structure: null
    coordinate: [8, 8]
    rotation: 0
    state: enabled

blocks:
"""
out = ROOT / "examples" / "iq_demo.grc"
out.write_text(header + "\n".join(blocks) + "\n\nconnections:\n" + "\n".join(lines) +
               "\n\nmetadata:\n  file_format: 1\n  grc_version: 3.10.10.0\n")
print(f"wrote {out}")
