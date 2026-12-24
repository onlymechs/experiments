"""How long does a video codec hold on to a frame?

Feeds 1080p frames at a steady 30 fps into an encoder, passes each packet straight to a decoder, and
times how long every frame takes to come out. No camera, network or display: only the codec.

    pip install av numpy
    python codec_latency.py "x264 default"      # one configuration
    python codec_latency.py --list
"""
import json, sys, time
from fractions import Fraction

import av
import numpy as np

W, H, FPS, SECONDS, WARMUP = 1920, 1080, 30, 8, 60  # the first 60 frames aren't counted
BITRATE = 6_000_000

# name: (encoder, encoder options, decoder threading: AUTO may work on several frames at once)
CONFIGS = {
    "x264 default": ("libx264", {}, "AUTO"),
    "x264 default, decoder one frame at a time": ("libx264", {}, "SLICE"),
    "x264 no B-frames, decoder one frame at a time": ("libx264", {"bf": "0"}, "SLICE"),
    "x264 zerolatency": ("libx264", {"tune": "zerolatency"}, "AUTO"),
    "x264 zerolatency, decoder one frame at a time": ("libx264", {"tune": "zerolatency"}, "SLICE"),
    "x264 zerolatency veryfast, decoder one frame at a time": (
        "libx264", {"tune": "zerolatency", "preset": "veryfast"}, "SLICE"),
    "x265 default, decoder one frame at a time": ("libx265", {"x265-params": "log-level=error"}, "SLICE"),
    "x265 zerolatency, decoder one frame at a time": (
        "libx265", {"tune": "zerolatency", "x265-params": "log-level=error"}, "SLICE"),
    "x265 zerolatency frame-threads=1, decoder one frame at a time": (
        "libx265", {"tune": "zerolatency", "x265-params": "log-level=error:frame-threads=1"}, "SLICE"),
}


def source(n):
    """n distinct frames of a moving test pattern, with some noise so it isn't trivially easy to code."""
    g = av.filter.Graph()
    src = g.add("testsrc2", f"size={W}x{H}:rate={FPS}")
    noise = g.add("noise", "alls=8:allf=t")
    fmt = g.add("format", "yuv420p")
    sink = g.add("buffersink")
    src.link_to(noise); noise.link_to(fmt); fmt.link_to(sink)
    g.configure()
    return [g.pull().to_ndarray() for _ in range(n)]


def run(name):
    codec, options, threading = CONFIGS[name]
    total = FPS * SECONDS
    frames = source(total)

    enc = av.CodecContext.create(codec, "w")
    enc.width, enc.height, enc.pix_fmt = W, H, "yuv420p"
    enc.time_base, enc.framerate = Fraction(1, FPS), Fraction(FPS, 1)
    enc.bit_rate, enc.gop_size = BITRATE, FPS * 2
    enc.options = options
    dec = av.CodecContext.create("hevc" if "265" in codec else "h264", "r")
    dec.thread_type = threading

    sent, got, sizes, kept = {}, {}, [], {}

    def drain(packets):
        for p in packets:
            sizes.append((p.is_keyframe, p.size))
            for f in dec.decode(p):
                got[f.pts] = time.perf_counter()
                if f.pts % 15 == 0:
                    kept[f.pts] = f

    start, late = time.perf_counter() + 0.1, 0
    for i in range(total):
        due = start + i / FPS
        while (left := due - time.perf_counter()) > 0:
            time.sleep(left if left > 0.002 else 0)
        late = max(late, time.perf_counter() - due) if i >= WARMUP else late
        f = av.VideoFrame.from_ndarray(frames[i], format="yuv420p")
        f.pts, f.time_base = i, Fraction(1, FPS)
        sent[i] = time.perf_counter()
        drain(enc.encode(f))
    # Frames still inside when the camera stops aren't counted: flushing would flatter the codec.
    ms = np.array([(got[i] - sent[i]) * 1000 for i in range(WARMUP, total) if i in got])

    def psnr(i):
        a, b = frames[i][:H].astype(np.float32), kept[i].to_ndarray()[:H].astype(np.float32)
        return 10 * np.log10(255**2 / np.mean((a - b) ** 2))

    return {
        "name": name,
        "median_ms": round(float(np.median(ms)), 1),
        "p95_ms": round(float(np.percentile(ms, 95)), 1),
        "max_ms": round(float(ms.max()), 1),
        "frames_still_inside": total - len(got),
        "measured": len(ms),
        "psnr_y_db": round(float(np.mean([psnr(i) for i in kept if i >= WARMUP])), 2),
        "mbps": round(sum(s for _, s in sizes) * 8 / (len(sizes) / FPS) / 1e6, 2),
        "worst_late_ms": round(late * 1000, 1),  # how far the 30 fps feed itself slipped
    }


if __name__ == "__main__":
    if sys.argv[1:] == ["--list"]:
        print("\n".join(CONFIGS))
    else:
        for name in sys.argv[1:] or CONFIGS:
            print(json.dumps(run(name)), flush=True)
