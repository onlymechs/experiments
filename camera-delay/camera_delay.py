"""How long from the camera's frame reaching the computer to the app having it as a BGR picture?

The start is the time the kernel's USB camera driver puts on each frame, when its first data arrives. So
exposure, sensor readout and the camera's own processing aren't included. No picture is saved or shown.

    python3 camera_delay.py mjpg-4k-cpu 8     # one way, seconds
"""
import json, sys, time
import gi
gi.require_version("Gst", "1.0"); gi.require_version("GstApp", "1.0")
from gi.repository import Gst, GstApp
import numpy as np

HD, UHD = "width=1920,height=1080,framerate=30/1", "width=3840,height=2160,framerate=30/1"
WAYS = {
    "yuyv-1080p": f"video/x-raw,format=YUY2,{HD}",
    "nv12-1080p": f"video/x-raw,format=NV12,{HD}",
    "mjpg-1080p-cpu": f"image/jpeg,{HD} ! jpegdec",
    "mjpg-1080p-gpu": f"image/jpeg,{HD} ! jpegparse ! nvjpegdec ! cudadownload",
    "mjpg-1080p60-cpu": f"image/jpeg,{HD} ! jpegdec".replace("30/1", "60/1"),
    "mjpg-4k-cpu": f"image/jpeg,{UHD} ! jpegdec",
    "mjpg-4k-gpu": f"image/jpeg,{UHD} ! jpegparse ! nvjpegdec ! cudadownload",
}
name, seconds, WARMUP = sys.argv[1], float(sys.argv[2]), 45
Gst.init(None)
p = Gst.parse_launch(f"v4l2src name=cam device=/dev/video0 ! {WAYS[name]} ! videoconvert n-threads=4 ! "
                     "video/x-raw,format=BGR ! appsink name=s sync=false max-buffers=1 drop=true")
arrive = []  # delay when GStreamer has the raw frame, before decoding


def age(pts):
    return (p.get_clock().get_time() - p.get_base_time() - pts) / 1e6


def probe(_, info):
    arrive.append(age(info.get_buffer().pts)); return Gst.PadProbeReturn.OK


p.get_by_name("cam").get_static_pad("src").add_probe(Gst.PadProbeType.BUFFER, probe)
p.set_state(Gst.State.PLAYING)
sink, delay, n = p.get_by_name("s"), [], 0
while True:
    s = sink.emit("try-pull-sample", 8 * Gst.SECOND)
    if s is None:
        m = p.get_bus().pop_filtered(Gst.MessageType.ERROR)
        sys.exit(f"{name}: no frame; {m.parse_error() if m else ''}")
    d, n = age(s.get_buffer().pts), n + 1
    if n == WARMUP:
        t0, c0, arrive[:] = time.monotonic(), time.process_time(), []
    if n < WARMUP:
        continue
    delay.append(d)
    if time.monotonic() - t0 >= seconds:
        break
wall, cpu = time.monotonic() - t0, time.process_time() - c0
q = lambda a, x: round(float(np.percentile(a, x)), 1)
print(json.dumps({"way": name, "frames": len(delay), "fps": round((len(delay) - 1) / wall, 1),
                  "received_median_ms": q(arrive, 50), "app_median_ms": q(delay, 50), "app_p95_ms": q(delay, 95),
                  "cpu_percent_of_one_core": round(100 * cpu / wall, 1)}), flush=True)
p.set_state(Gst.State.NULL)
