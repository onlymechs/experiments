"""Receives the stand-in camera, decodes it one way, and reports delay, decode time and CPU use as JSON.

Delay runs from the moment the frame was made to the moment the app has it, on one machine's clock.
"""
import json, sys, time
import gi
gi.require_version("Gst", "1.0"); gi.require_version("GstApp", "1.0")
from gi.repository import Gst, GstApp
import numpy as np

name, port, seconds = sys.argv[1], sys.argv[2], float(sys.argv[3])
CELL, BITS, WARMUP = 16, 48, 60
# name: (decoder, what follows it, format the app gets)
WAYS = {
    "cpu-default": ("avdec_h264 name=dec", "videoconvert", "BGR"),
    "gpu-default": ("nvh264dec name=dec", "cudadownload ! videoconvert", "BGR"),
    "gpu-nodelay": ("nvh264dec name=dec max-display-delay=0", "cudadownload ! videoconvert", "BGR"),
    "gpu-convert": ("nvh264dec name=dec",
                    "cudaconvert ! video/x-raw(memory:CUDAMemory),format=BGRx ! cudadownload", "BGRx"),
    # frames stay in GPU memory, as a detector would want them
    "gpu-stay": ("nvh264dec name=dec", "cudaconvert", "cuda"),
}
decoder, after, fmt = WAYS[name]
caps = "video/x-raw(memory:CUDAMemory),format=BGRx" if fmt == "cuda" else f"video/x-raw,format={fmt}"
Gst.init(None)
p = Gst.parse_launch(f"rtspsrc location=rtsp://127.0.0.1:{port}/cam latency=0 protocols=tcp ! rtph264depay ! h264parse ! "
                     f"{decoder} ! "
                     f"{after} ! {caps} ! appsink name=s sync=false max-buffers=1 drop=true")
sink, dec = p.get_by_name("s"), p.get_by_name("dec")
into, spent = {}, []


def on_in(_, info):
    into[info.get_buffer().pts] = time.monotonic(); return Gst.PadProbeReturn.OK


def on_out(_, info):
    t = into.pop(info.get_buffer().pts, None)
    if t: spent.append((time.monotonic() - t) * 1000)
    return Gst.PadProbeReturn.OK


dec.get_static_pad("sink").add_probe(Gst.PadProbeType.BUFFER, on_in)
dec.get_static_pad("src").add_probe(Gst.PadProbeType.BUFFER, on_out)
p.set_state(Gst.State.PLAYING)
delay, n, t0, c0 = [], 0, None, None
while True:
    s = sink.emit("try-pull-sample", 10 * Gst.SECOND)
    if s is None:
        m = p.get_bus().pop_filtered(Gst.MessageType.ERROR)
        sys.exit(f"{name}: no frame; {m.parse_error() if m else ''}")
    now, n = time.monotonic_ns() // 1000, n + 1
    if n == WARMUP:
        t0, c0, spent[:] = time.monotonic(), time.process_time(), []
    if n < WARMUP:
        continue
    b, st = s.get_buffer(), s.get_caps().get_structure(0)
    w, ch = st.get_value("width"), {"BGR": 3, "BGRx": 4, "cuda": 4}[fmt]
    if fmt != "cuda":  # reading back a GPU frame would add the copy this way avoids
        row = np.frombuffer(b.extract_dup(CELL // 2 * ((w * ch + 3) & ~3), BITS * CELL * ch), np.uint8)
        us = sum(int(row[(k * CELL + CELL // 2) * ch + 1] > 125) << k for k in range(BITS))
        delay.append((now - us) / 1000)
    if time.monotonic() - t0 >= seconds:
        break
wall, cpu = time.monotonic() - t0, time.process_time() - c0
q = lambda a, x: round(float(np.percentile(a, x)), 1) if len(a) else None
print(json.dumps({"way": name, "width": w, "frames": n - WARMUP, "fps": round((n - WARMUP) / wall, 1),
                  "delay_median_ms": q(delay, 50), "delay_p95_ms": q(delay, 95), "decoder_median_ms": q(spent, 50),
                  "decoder_p95_ms": q(spent, 95), "cpu_percent_of_one_core": round(100 * cpu / wall, 1)}), flush=True)
p.set_state(Gst.State.NULL)
