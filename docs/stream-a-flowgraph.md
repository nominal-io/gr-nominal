# Stream a flowgraph

{.lead}
Send a signal from GNU Radio to Nominal

Add **Nominal Sink** to a flowgraph and run it. With the fields left empty, the block creates an
asset, a dataset and a run, and writes your signal to a channel.

**Requirements:** GNU Radio 3.10 and `gr-nominal[desktop]` in one Python environment, as in the
[overview](index.md).

## Set up credentials

Create a [profile](https://nominal-io.github.io/nominal-client/guides/api-keys-setup/), or set a
token in the environment:

```shell
nom config profile add          # or: export NOMINAL_TOKEN=<token>
```

The block uses the **Token** field, then `NOMINAL_TOKEN`, then the active profile. Leave the field
empty, so the flowgraph file holds no secret.

## Add the block

1. Connect a float or complex stream to **Nominal Sink**.
2. Set **Input type**, **Channel** and **Sample rate**.
3. Set **Decimation** to keep every Nth sample.
4. Run the flowgraph.

```{figure} images/block_properties.png
:alt: Properties of the Nominal Sink block in GNU Radio Companion
:width: 60%
```

The block prints links to the asset and the run it created:

```text
[nominal sink] created asset https://app.gov.nominal.io/.../assets/ri.scout...
[nominal sink] streaming 'gr.sine' to ri.catalog... with the rust backend
[nominal sink] created run https://app.gov.nominal.io/.../runs/ri.scout...
```

The run starts with the first sample and ends when the flowgraph stops. Several **Nominal Sink**
blocks in one flowgraph share the asset and run.

## Example

`examples/filter_demo.grc` adds a 50 Hz tone, a 400 Hz tone and noise, and low-pass filters the
sum at 100 Hz. One **Nominal Sink** streams the noisy signal and another the filtered one. GNU
Radio shows the same signals as they stream:

```{figure} images/filter_demo.png
:alt: GNU Radio time sink showing a noisy signal and its low-pass filtered sine
:width: 80%
```

## Write to existing resources

| Set | Result |
|---|---|
| **Dataset RID** | Writes to that dataset. Creates no asset or run. |
| **Asset RID** | Uses that asset's `gnuradio` dataset, and creates a run on the asset. |
| **Run RID** | Attaches to that run and leaves its times alone. |

## Timestamps

Points start at **Start time**, or at the arrival time of the first block, and advance by
`1 / sample rate`. Use **Start time** for a recording, as in
[FM demodulation](fm-demodulation.md).

## Next

[Block reference](block-reference.md) lists every field.
