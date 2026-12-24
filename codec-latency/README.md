# Codec delay

Feeds 1080p frames into an encoder at 30 fps, passes each packet to a decoder, and times every frame.

```bash
pip install av numpy
python codec_latency.py --list                # the settings
python codec_latency.py "x264 zerolatency"    # one of them, or all without a name (about 90 seconds)
python where_frames_wait.py                   # counts the frames each side holds; no timing
```

Run on 2026-12-23 on a Mac with an Apple M4 Max (16 CPU cores), macOS 27.3.1, Python 3.9 and PyAV 15.1.0, which brings its own
FFmpeg (libavcodec 61.19.101). `results-pass1.jsonl` and `results-pass2.jsonl` are the two passes, the second in reverse
order except for its last line. `where_frames_wait.txt` has the counts.
