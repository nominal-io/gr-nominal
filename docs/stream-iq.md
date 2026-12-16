# Stream raw IQ

{.lead}
Send complex samples at the radio's rate

Set **Input type** to **Complex** and the block writes two channels, `<channel>.i` and
`<channel>.q`. The example flowgraph streams 2 seconds of an RTL-SDR recording at 2.4 MS/s.

**Requirements:** a `cu8` recording from an RTL-SDR, and the setup in
[Stream a flowgraph](stream-a-flowgraph.md). To record one:

```shell
rtl_sdr -f 97e6 -s 2.4e6 -n 36000000 recording.cu8
```

## Run the example

1. Open `examples/iq_demo.grc` in GNU Radio Companion.

   ```{figure} images/iq_flowgraph.png
   :alt: Flowgraph that reads a recording, converts it to complex samples, and feeds Nominal Sink and a frequency sink
   :width: 100%
   ```

2. Set the **File Source** path to your recording, and **samp_rate** to its sample rate.
3. Set **Dry run** on **Nominal Sink** to `False`, and run.

The 2 second run writes 4,800,000 points to each channel. A frequency plot shows the spectrum
while it streams. The station is at 97.5 MHz:

```{figure} images/iq_demo.png
:alt: GNU Radio frequency sink showing an FM station near 97.5 MHz
:width: 80%
```

## Rate

Nominal stores one timestamp per point. Noise-like IQ takes about 22 bytes per sample on the
wire, so 2.4 MS/s needs about 430 Mbit/s. `nominal-streaming` serializes about 10 MS/s on a
laptop, so the uplink is the limit.

| If the flowgraph stalls | Do this |
|---|---|
| The uplink is slower than the stream | Raise **Decimation**. |
| The link drops now and then | Set **Fallback file** to an `.avro` path. Failed batches go there. |

## Next

[FM demodulation](fm-demodulation.md) streams a demodulated signal instead of raw IQ.
