"""Generate examples/filter_demo.grc: two tones plus noise, low-pass filtered, shown in Qt and sent to Nominal."""

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
source = (ROOT / "nominal_sink_epy.py").read_text()
indented = "".join(("      " + line if line.strip() else "") + "\n" for line in source.splitlines())


def block(name, id_, params, x, y, extra=""):
    lines = [f"- name: {name}", f"  id: {id_}", "  parameters:"]
    lines += [f"    {k}: {v}" for k, v in params.items()]
    lines += [extra] if extra else []
    lines += [
        "  states:", "    bus_sink: false", "    bus_source: false", "    bus_structure: null",
        f"    coordinate: [{x}, {y}]", "    rotation: 0", "    state: true",
    ]
    return "\n".join(lines)


common = {"affinity": "''", "alias": "''", "comment": "''", "maxoutbuf": "'0'", "minoutbuf": "'0'"}


def sig(name, freq, amp, y):
    return block(name, "analog_sig_source_x", {**common, "amp": amp, "freq": freq, "offset": "'0'", "phase": "'0'",
                 "samp_rate": "samp_rate", "type": "float", "waveform": "analog.GR_SIN_WAVE"}, 40, y)


def nominal(name, channel, y):
    params = {
        "_source_code": "|\n" + indented.rstrip("\n"),
        "affinity": "''", "alias": "''", "base_url": "'\"\"'",
        "channel": f"'\"{channel}\"'", "comment": "''", "asset_rid": "'\"\"'", "run_rid": "'\"\"'", "asset_name": "'\"\"'", "run_name": "'\"\"'", "create_run": "'True'", "profile": "'\"\"'", "backend": "'\"auto\"'", "fallback_file": "'\"\"'", "dataset_rid": "'\"\"'", "decimation": "'8'",
        "dry_run": "'True'", "flush_secs": "'1.0'", "maxoutbuf": "'0'", "minoutbuf": "'0'",
        "samp_rate": "samp_rate", "start_time": "'\"\"'", "tags": "'\"source=gnuradio\"'", "token": "'\"\"'",
    }
    return block(name, "epy_block", params, 900, y)


qt = block("qtgui_time_sink_x_0", "qtgui_time_sink_x", {
    **{k: v for k, v in common.items() if k not in ("maxoutbuf", "minoutbuf")},
    "autoscale": "'False'", "axislabels": "'True'", "color1": "blue", "color2": "red", "ctrlpanel": "'False'",
    "entags": "'False'", "grid": "'True'", "gui_hint": "''", "label1": "'Noisy (50 Hz + 400 Hz + noise)'",
    "label2": "'Low-pass 100 Hz'", "legend": "'True'", "name": "'\"\"'", "nconnections": "'2'",
    "size": "'1024'", "srate": "samp_rate", "stemplot": "'False'", "tr_chan": "'0'", "tr_delay": "'0'",
    "tr_level": "'0.0'", "tr_mode": "qtgui.TRIG_MODE_FREE", "tr_slope": "qtgui.TRIG_SLOPE_POS", "tr_tag": "''",
    "type": "float", "update_time": "'0.10'", "width1": "'1'", "width2": "'2'", "ymax": "'3'", "ymin": "'-3'",
    "yunit": "''",
}, 900, 330)

grc = f"""options:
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
    id: filter_demo
    max_nouts: '0'
    output_language: python
    placement: (0,0)
    qt_qss_theme: ''
    realtime_scheduling: ''
    run: 'True'
    run_command: '{{python}} -u {{filename}}'
    run_options: prompt
    sizing_mode: fixed
    thread_safe_setters: ''
    title: Filter demo with Nominal sink
    window_size: ''
  states:
    bus_sink: false
    bus_source: false
    bus_structure: null
    coordinate: [8, 8]
    rotation: 0
    state: enabled

blocks:
{block("samp_rate", "variable", {"comment": "''", "value": "'32000'"}, 200, 12)}
{sig("tone_50", "'50'", "'1'", 140)}
{sig("tone_400", "'400'", "'0.5'", 260)}
{block("noise", "analog_noise_source_x", {**common, "amp": "'0.3'", "noise_type": "analog.GR_GAUSSIAN", "seed": "'0'", "type": "float"}, 40, 380)}
{block("adder", "blocks_add_xx", {**common, "num_inputs": "'3'", "type": "float", "vlen": "'1'"}, 300, 240)}
{block("throttle", "blocks_throttle2", {**common, "ignoretag": "'True'", "limit": "auto", "maximum": "'0.1'", "samples_per_second": "samp_rate", "type": "float", "vlen": "'1'"}, 480, 240)}
{block("lpf", "low_pass_filter", {**common, "beta": "'6.76'", "cutoff_freq": "'100'", "decim": "'1'", "gain": "'1'", "interp": "'1'", "samp_rate": "samp_rate", "type": "fir_filter_fff", "width": "'50'", "win": "window.WIN_HAMMING"}, 660, 240)}
{nominal("nominal_raw", "gr.filter_demo.noisy", 140)}
{nominal("nominal_filtered", "gr.filter_demo.lowpass", 240)}
{qt}

connections:
- [tone_50, '0', adder, '0']
- [tone_400, '0', adder, '1']
- [noise, '0', adder, '2']
- [adder, '0', throttle, '0']
- [throttle, '0', lpf, '0']
- [throttle, '0', nominal_raw, '0']
- [throttle, '0', qtgui_time_sink_x_0, '0']
- [lpf, '0', nominal_filtered, '0']
- [lpf, '0', qtgui_time_sink_x_0, '1']

metadata:
  file_format: 1
  grc_version: 3.10.10.0
"""
out = ROOT / "examples" / "filter_demo.grc"
out.write_text(grc)
print(f"wrote {out}")
