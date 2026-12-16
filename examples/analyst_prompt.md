Create a workbook for the run "gnuradio-fm-demo run". Its dataset has two channels, both written by GNU Radio from a 15 second RTL-SDR recording of a broadcast FM station at 97.5 MHz.

- `gr.fm.audio`: demodulated mono audio, sampled at 24 kHz. Values are in full scale, from -1 to 1.
- `gr.fm.rssi_dbfs`: signal level of the 200 kHz FM channel in dBFS, sampled at 100 Hz. Values at -120 are filter warm-up at the start and can be ignored.

Add three panels:

1. A time series of `gr.fm.rssi_dbfs` over the whole run.
2. A time series of `gr.fm.audio` over the whole run.
3. A frequency (spectrum) plot of `gr.fm.audio` over the whole run, with the x-axis from 0 to 12 kHz and a log y-axis.

Then tell me, from the data: the average and peak signal level, the RMS of the audio for each second, and whether the audio level changes noticeably during the 15 seconds.
