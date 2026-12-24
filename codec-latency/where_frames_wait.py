"""Counts, without any timing, how many frames the encoder and the decoder each hold back.

    python where_frames_wait.py
"""
import sys
from fractions import Fraction

import av

from codec_latency import BITRATE, CONFIGS, FPS, H, W, source


def held(name, frames, extra=None, dec_threads=None):
    codec, options, threading = CONFIGS[name]
    enc = av.CodecContext.create(codec, "w")
    enc.width, enc.height, enc.pix_fmt = W, H, "yuv420p"
    enc.time_base, enc.framerate = Fraction(1, FPS), Fraction(FPS, 1)
    enc.bit_rate, enc.gop_size, enc.options = BITRATE, FPS * 2, {**options, **(extra or {})}
    dec = av.CodecContext.create("hevc" if "265" in codec else "h264", "r")
    dec.thread_type = threading
    if dec_threads:
        dec.thread_count = dec_threads
    packets = decoded = 0
    for i, a in enumerate(frames):
        f = av.VideoFrame.from_ndarray(a, format="yuv420p")
        f.pts, f.time_base = i, Fraction(1, FPS)
        for p in enc.encode(f):
            packets += 1
            decoded += len(dec.decode(p))
    return f"{name} {extra or ''} {'decoder threads ' + str(dec_threads) if dec_threads else ''}: " \
           f"encoder holds {len(frames) - packets}, decoder holds {packets - decoded}"


if __name__ == "__main__":
    frames = source(120)
    group = sys.argv[1] if len(sys.argv) > 1 else "all"
    if group in ("all", "x264"):
        for n in CONFIGS:
            if n.startswith("x264"):
                print(held(n, frames), flush=True)
        for t in (2, 4, 8):
            print(held("x264 zerolatency", frames, dec_threads=t), flush=True)
        print(held("x264 no B-frames, decoder one frame at a time", frames, {"rc-lookahead": "0"}), flush=True)
    if group in ("all", "x265"):
        for n in CONFIGS:
            if n.startswith("x265"):
                print(held(n, frames), flush=True)
        n = "x265 zerolatency, decoder one frame at a time"
        print(held(n, frames, {"x265-params": "log-level=error:frame-threads=1"}), flush=True)
