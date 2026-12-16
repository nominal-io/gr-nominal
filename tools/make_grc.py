"""Generate examples/nominal_sink_demo.grc from nominal_sink_epy.py, so the embedded source never drifts."""

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
source = (ROOT / "nominal_sink_epy.py").read_text()
indented = "".join(("      " + line if line.strip() else "") + "\n" for line in source.splitlines())

STATES = """  states:
    bus_sink: false
    bus_source: false
    bus_structure: null
    coordinate: [{x}, {y}]
    rotation: 0
    state: true
"""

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
    id: nominal_sink_demo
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
    title: Nominal Sink Demo
    window_size: ''
  states:
    bus_sink: false
    bus_source: false
    bus_structure: null
    coordinate: [8, 8]
    rotation: 0
    state: enabled

blocks:
- name: samp_rate
  id: variable
  parameters:
    comment: ''
    value: '32000'
""" + STATES.format(x=200, y=12) + """- name: analog_sig_source_x_0
  id: analog_sig_source_x
  parameters:
    affinity: ''
    alias: ''
    amp: '1'
    comment: ''
    freq: '5'
    maxoutbuf: '0'
    minoutbuf: '0'
    offset: '0'
    phase: '0'
    samp_rate: samp_rate
    type: float
    waveform: analog.GR_SIN_WAVE
""" + STATES.format(x=40, y=140) + """- name: blocks_throttle2_0
  id: blocks_throttle2
  parameters:
    affinity: ''
    alias: ''
    comment: ''
    ignoretag: 'True'
    limit: auto
    maximum: '0.1'
    maxoutbuf: '0'
    minoutbuf: '0'
    samples_per_second: samp_rate
    type: float
    vlen: '1'
""" + STATES.format(x=300, y=140) + f"""- name: nominal_sink
  id: epy_block
  parameters:
    _source_code: |
{indented}    affinity: ''
    alias: ''
    asset_name: '""'
    asset_rid: '""'
    backend: '"auto"'
    base_url: '""'
    create_run: 'True'
    fallback_file: '""'
    profile: '""'
    run_name: '""'
    run_rid: '""'
    channel: '"gr.sine"'
    comment: Set dry_run to False to upload. With no token it uses NOMINAL_TOKEN or your Nominal profile, and with no dataset it creates an asset and run
    dataset_rid: '""'
    decimation: '32'
    dry_run: 'True'
    flush_secs: '1.0'
    maxoutbuf: '0'
    minoutbuf: '0'
    samp_rate: samp_rate
    start_time: '""'
    tags: '"source=gnuradio"'
    token: '""'
""" + STATES.format(x=560, y=140) + """
connections:
- [analog_sig_source_x_0, '0', blocks_throttle2_0, '0']
- [blocks_throttle2_0, '0', nominal_sink, '0']

metadata:
  file_format: 1
  grc_version: 3.10.10.0
"""

out = ROOT / "examples" / "nominal_sink_demo.grc"
out.write_text(grc)
print(f"wrote {out}")
