"""Generate examples/fm_demo.grc: demodulate a real RTL-SDR FM recording and stream audio and signal level to Nominal.

Uses the packaged gr_nominal block, so GRC_BLOCKS_PATH must include its grc directory."""

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RECORDING = "recording.cu8"  # set to your own cu8 recording
WAV = "audio.wav"
START = "2026-12-14T16:37:19.515706Z"  # core:datetime in the recording's SigMF metadata


COORD = {
    "samp_rate": (200, 12), "chan_rate": (350, 12), "audio_rate": (500, 12), "station_offset": (650, 12),
    "src": (20, 150), "throttle": (250, 150), "to_float": (480, 150), "dc": (640, 150), "scale": (860, 150),
    "deint": (20, 330), "to_complex": (250, 330), "xlate": (480, 330), "demod": (720, 330), "deemph": (920, 330),
    "audio_lpf": (20, 520), "nominal_audio": (250, 520), "wav": (480, 520), "audio_scope": (700, 520),
    "spectrum": (920, 520),
    "mag2": (20, 720), "avg": (250, 720), "floor": (480, 720), "db": (640, 720), "nominal_rssi": (860, 720),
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


def nominal(name, channel, rate, decimation, y):
    return block(name, "nominal_sink", {
        "affinity": "''", "alias": "''", "asset_name": q("FM demodulation"), "asset_rid": q(""), "backend": "auto",
        "base_url": q(""), "channel": q(channel), "comment": "''", "create_run": "'True'", "dataset_rid": q(""),
        "decimation": f"'{decimation}'", "dry_run": "'True'", "fallback_file": q(""), "flush_secs": "'1.0'",
        "profile": q(""), "run_name": q("FM demodulation"), "run_rid": q(""), "samp_rate": rate,
        "start_time": q(START), "tags": q("source=gnuradio"), "token": q(""), "type": "float"}, 1100, y)


blocks = [
    block("samp_rate", "variable", {"comment": "'RTL-SDR sample rate of the recording'", "value": "'2400000'"}, 200, 12),
    block("chan_rate", "variable", {"comment": "'after decimating by 10'", "value": "'240000'"}, 330, 12),
    block("audio_rate", "variable", {"comment": "''", "value": "'48000'"}, 450, 12),
    block("station_offset", "variable", {"comment": "'station 97.5 MHz minus recording center 97.0 MHz'", "value": "'500000'"}, 570, 12),
    block("src", "blocks_file_source", {**com, "begin_tag": "pmt.PMT_NIL", "file": q(RECORDING), "length": "'0'",
          "offset": "'0'", "repeat": "'False'", "type": "byte", "vlen": "'1'"}, 20, 140),
    block("throttle", "blocks_throttle2", {**com, "ignoretag": "'True'", "limit": "auto", "maximum": "'0.1'",
          "samples_per_second": "samp_rate * 2", "type": "byte", "vlen": "'1'"}, 220, 140),
    block("to_float", "blocks_uchar_to_float", {**com}, 420, 140),
    block("dc", "blocks_add_const_vxx", {**com, "const": "'-127.5'", "type": "float", "vlen": "'1'"}, 580, 140),
    block("scale", "blocks_multiply_const_vxx", {**com, "const": "'1/127.5'", "type": "float", "vlen": "'1'"}, 740, 140),
    block("deint", "blocks_deinterleave", {**com, "blocksize": "'1'", "num_streams": "'2'", "type": "float", "vlen": "'1'"}, 20, 300),
    block("to_complex", "blocks_float_to_complex", {**com, "vlen": "'1'"}, 220, 300),
    block("xlate", "freq_xlating_fir_filter_xxx", {**com, "center_freq": "station_offset", "decim": "'10'",
          "samp_rate": "samp_rate", "taps": "firdes.low_pass(1, samp_rate, 100e3, 30e3)", "type": "ccf"}, 420, 300),
    block("demod", "analog_quadrature_demod_cf", {**com, "gain": "chan_rate/(2*math.pi*75e3)"}, 640, 300),
    block("deemph", "analog_fm_deemph", {**com, "samp_rate": "chan_rate", "tau": "75e-6"}, 840, 300),
    block("audio_lpf", "low_pass_filter", {**com, "beta": "'6.76'", "cutoff_freq": "'15000'", "decim": "'5'",
          "gain": "'1'", "interp": "'1'", "samp_rate": "chan_rate", "type": "fir_filter_fff", "width": "'4000'",
          "win": "window.WIN_HAMMING"}, 1040, 300),
    block("mag2", "blocks_complex_to_mag_squared", {**com, "vlen": "'1'"}, 640, 440),
    block("avg", "blocks_moving_average_xx", {**com, "length": "'2400'", "max_iter": "'4000'", "scale": "'1/2400'",
          "type": "float", "vlen": "'1'"}, 840, 440),
    block("floor", "blocks_add_const_vxx", {**com, "const": "'1e-12'", "type": "float", "vlen": "'1'"}, 940, 520),
    block("db", "blocks_nlog10_ff", {**com, "k": "'0'", "n": "'10'", "vlen": "'1'"}, 1040, 440),
    block("wav", "blocks_wavfile_sink", {**com, "append": "'False'", "bits_per_sample1": "FORMAT_PCM_16",
          "file": q(WAV), "format": "FORMAT_WAV", "nchan": "'1'", "samp_rate": "audio_rate"}, 1240, 300),
    nominal("nominal_audio", "gr.fm.audio", "audio_rate", 2, 140),
    nominal("nominal_rssi", "gr.fm.rssi_dbfs", "chan_rate", 2400, 560),
    block("spectrum", "qtgui_freq_sink_x", {"affinity": "''", "alias": "''", "comment": "''", "autoscale": "'False'",
          "average": "'0.2'", "axislabels": "'True'", "bw": "samp_rate", "color1": "blue", "ctrlpanel": "'False'",
          "fc": "97e6", "fftsize": "'2048'", "freqhalf": "'True'", "grid": "'True'", "gui_hint": "''",
          "label": "'Power'", "label1": "'RTL-SDR 97.0 MHz center'", "legend": "'True'", "maxoutbuf": "'0'",
          "minoutbuf": "'0'", "name": "'\"\"'", "nconnections": "'1'", "showports": "'True'", "tr_chan": "'0'",
          "tr_level": "'0.0'", "tr_mode": "qtgui.TRIG_MODE_FREE", "tr_tag": "''", "type": "complex",
          "units": "dB", "update_time": "'0.10'", "width1": "'1'", "wintype": "window.WIN_BLACKMAN_hARRIS",
          "ymax": "'-20'", "ymin": "'-100'"}, 420, 440),
    block("audio_scope", "qtgui_time_sink_x", {"affinity": "''", "alias": "''", "comment": "''", "autoscale": "'False'",
          "axislabels": "'True'", "color1": "blue", "ctrlpanel": "'False'", "entags": "'False'", "grid": "'True'",
          "gui_hint": "''", "label1": "'FM audio'", "legend": "'True'", "name": "'\"\"'", "nconnections": "'1'",
          "size": "'2048'", "srate": "audio_rate", "stemplot": "'False'", "tr_chan": "'0'", "tr_delay": "'0'",
          "tr_level": "'0.0'", "tr_mode": "qtgui.TRIG_MODE_FREE", "tr_slope": "qtgui.TRIG_SLOPE_POS", "tr_tag": "''",
          "type": "float", "update_time": "'0.10'", "width1": "'1'", "ymax": "'1'", "ymin": "'-1'", "yunit": "''",
          "maxoutbuf": "'0'", "minoutbuf": "'0'"}, 1240, 440),
]

conns = [("src", "throttle"), ("throttle", "to_float"), ("to_float", "dc"), ("dc", "scale"), ("scale", "deint")]
lines = [f"- [{a}, '0', {b}, '0']" for a, b in conns]
lines += ["- [deint, '0', to_complex, '0']", "- [deint, '1', to_complex, '1']"]
lines += [f"- [{a}, '0', {b}, '0']" for a, b in [
    ("to_complex", "xlate"), ("to_complex", "spectrum"), ("xlate", "demod"), ("demod", "deemph"),
    ("deemph", "audio_lpf"), ("audio_lpf", "wav"), ("audio_lpf", "audio_scope"), ("audio_lpf", "nominal_audio"),
    ("xlate", "mag2"), ("mag2", "avg"), ("avg", "floor"), ("floor", "db"), ("db", "nominal_rssi")]]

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
    id: fm_demo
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
    title: FM demodulation of an RTL-SDR recording, streamed to Nominal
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
out = ROOT / "examples" / "fm_demo.grc"
out.write_text(header + "\n".join(blocks) + "\n\nconnections:\n" + "\n".join(lines) +
               "\n\nmetadata:\n  file_format: 1\n  grc_version: 3.10.10.0\n")
print(f"wrote {out}")
