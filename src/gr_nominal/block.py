"""The GNU Radio block."""

import numpy as np
from gnuradio import gr

from .core import NominalWriter


class nominal_sink(gr.sync_block):
    """Sink that writes float or complex samples to a Nominal dataset."""

    def __init__(self, dtype=np.complex64, **settings):
        """Create the block.

        Example:
            ```python
            tb.connect(source, gr_nominal.nominal_sink(np.complex64, channel="rx", samp_rate=2.4e6))
            ```

        Args:
            dtype (type): ``numpy.complex64`` for IQ or ``numpy.float32``.
            **settings: Passed to :class:`gr_nominal.core.NominalWriter`.
        """
        gr.sync_block.__init__(self, name="Nominal Sink", in_sig=[dtype], out_sig=None)
        self._writer = NominalWriter(is_complex=np.dtype(dtype).kind == "c", **settings)

    def start(self):
        self._writer.start()
        return True

    def work(self, input_items, output_items):
        self._writer.process(input_items[0])
        return len(input_items[0])

    def stop(self):
        self._writer.stop()
        return True
