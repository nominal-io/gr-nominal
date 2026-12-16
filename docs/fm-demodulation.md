# FM demodulation

{.lead}
Demodulate a real recording and analyze it in Nominal

The example flowgraph demodulates a broadcast FM recording. It streams the audio and the channel
level to Nominal, shows the spectrum and the audio in GNU Radio, and writes a WAV file.

**Requirements:** a `cu8` recording of an FM station, and the setup in
[Stream a flowgraph](stream-a-flowgraph.md).

## Run the example

1. Open `examples/fm_demo.grc` in GNU Radio Companion.

   ```{figure} images/fm_flowgraph.png
   :alt: FM demodulation flowgraph with two Nominal Sink blocks, a WAV sink, a time sink and a frequency sink
   :width: 100%
   ```

2. Set the **File Source** path to your recording.
3. Set **samp_rate** to the recording's sample rate and **station_offset** to the station's
   frequency minus the recording's center frequency.
4. On both **Nominal Sink** blocks, set **Start time** to the recording's capture time, and
   **Dry run** to `False`.
5. Run the flowgraph.

The window shows the recording's spectrum above and the demodulated audio below:

```{figure} images/fm_demo.png
:alt: GNU Radio window with the spectrum of an FM station above and its demodulated audio below
:width: 80%
```

Check **station_offset** on the spectrum plot. A wrong value shows up as a large constant offset
in the audio.

## What streams

| Channel | Rate | Content |
|---|---:|---|
| `gr.fm.audio` | 24 kHz | Demodulated mono audio, from -1 to 1. |
| `gr.fm.rssi_dbfs` | 100 Hz | Level of the 200 kHz channel, in dBFS. |

The level channel reads -120 dBFS while its averaging filter fills at the start.

## Analyze it

Open the run in Nominal and give the analyst this prompt:

```{literalinclude} ../examples/analyst_prompt.md
:language: text
```

## Next

[Block reference](block-reference.md) lists every field.
