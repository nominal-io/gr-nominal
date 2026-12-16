# GNU Radio World

{.lead}
Use the block in the browser

[GNU Radio World](https://gnuradioworld.com) runs GNU Radio in the browser. Python runs there in
Pyodide, so the block ships as a single file for the **Embedded Python Block**. This path is
experimental: it has been tested against a mock server, not in a browser.

**Requirements:** a dataset RID and an API token.

## Add the block

1. Add an **Embedded Python Block** and paste in `nominal_sink_epy.py`, or open `examples/nominal_sink_demo.grc`.
2. Set **dataset_rid**, **token**, **samp_rate** and **channel**.
3. Set **dry_run** to `False`, and run.

For IQ, set `IN_DTYPE = np.complex64` at the top of the file.

## Differences from desktop

| | Desktop | Browser |
|---|---|---|
| Token | Field, environment or profile | **token** field only |
| Asset and run | Created for you | Not created. Set **dataset_rid**. |
| Upload | `nominal-streaming` | JSON over HTTP, up to 50,000 points per request |
| Timestamps | **start_time** or first block | **start_time** or first block. Stream tags are not available. |

Nominal must allow cross-origin requests from `gnuradioworld.com`. The token is visible to anyone
who opens the flowgraph, so use one that can write to a single dataset.
