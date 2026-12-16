# Nominal Sink for GNU Radio

{.lead}
A GNU Radio block that streams float or IQ samples to a Nominal dataset.

It creates the asset, dataset and run for you, reads your token from the environment or a
Nominal profile, and uploads with `nominal-streaming` on a desktop.

```shell
pip install "gr-nominal[desktop]"
gnuradio-companion
```

Install it into the environment that has GNU Radio, such as a conda or radioconda environment. The
`desktop` extra needs Python 3.11 or later; without it the block uploads over JSON. The
install puts the block definition where Companion looks for it, and **Nominal Sink** appears in
the **[Nominal]** category. If your GNU Radio lives elsewhere, run
`python -m gr_nominal install-blocks`, or set `GRC_BLOCKS_PATH` to the output of
`python -m gr_nominal grc-path`.

Until the first release, install from the repository:
`pip install "gr-nominal[desktop] @ git+https://github.com/nominal-io/gr-nominal"`.

::::{grid} 1 1 2 2
:gutter: 3

:::{grid-item-card} Stream a flowgraph
:link: stream-a-flowgraph
:link-type: doc
Set up credentials, add the block and find the data in Nominal.
:::

:::{grid-item-card} Stream raw IQ
:link: stream-iq
:link-type: doc
Send complex samples at the radio's rate.
:::

:::{grid-item-card} FM demodulation
:link: fm-demodulation
:link-type: doc
Demodulate a real RTL-SDR recording and analyze it in Nominal.
:::

:::{grid-item-card} GNU Radio World
:link: gnuradio-world
:link-type: doc
Use the block in the browser.
:::
::::

```{toctree}
:hidden:

Overview <self>
stream-a-flowgraph
stream-iq
fm-demodulation
gnuradio-world
block-reference
```
