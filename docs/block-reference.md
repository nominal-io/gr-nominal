# Block reference

{.lead}
Fields of **Nominal Sink**

Complex input writes `<channel>.i` and `<channel>.q`. The Embedded Python Block uses the same names
in lowercase, such as `dataset_rid`.

| Field | Default | Description |
|---|---|---|
| **Input type** | Complex | `complex` or `float`. |
| **Channel** | `gr.sample` | Channel name. |
| **Sample rate** | | Input rate in Hz. Sets the spacing of timestamps. |
| **Decimation** | 1 | Keep every Nth sample. |
| **Dataset RID** | | Dataset to write to. Empty creates one, or uses the asset's. |
| **Asset RID** | | Existing asset. Empty creates one unless a dataset is set. |
| **Run RID** | | Existing run to attach to. Empty creates one when there is an asset. |
| **New asset name** | Start time of the flowgraph | Name for a created asset. |
| **New run name** | Asset name | Name for a created run. |
| **Create run** | `True` | Turn run creation off. |
| **Token** | | API token. Empty uses `NOMINAL_TOKEN`, then the profile. |
| **Profile** | Active profile | Nominal profile name. |
| **Base URL** | | REST API base URL ending in `/api`. Empty uses `NOMINAL_BASE_URL`, then the profile. |
| **Tags** | | Channel tags as `key=value,key=value`. |
| **Start time** | | ISO 8601 UTC time of the first sample. Empty uses the arrival time. |
| **Flush interval** | 1.0 | Seconds between uploads on the JSON backend. |
| **Backend** | `auto` | `auto` uses `nominal-streaming` when installed. `rust` requires it. `http` sends JSON. |
| **Fallback file** | | Avro file for failed batches. `nominal-streaming` only. |
| **Dry run** | `False` | Compute everything. Send and create nothing. |

Non-finite values are dropped. If the block cannot start, for example without a token, it prints
`DISABLED` with the reason and discards its input so the flowgraph keeps running.
