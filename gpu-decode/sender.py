"""A stand-in IP camera: serves H.264 over RTSP at a steady 30 fps, with the time burned into every frame.

    python3 sender.py 1920 1080 8554
"""
import os, sys, threading, time
import gi
gi.require_version("Gst", "1.0"); gi.require_version("GstRtspServer", "1.0"); gi.require_version("GstApp", "1.0")
from gi.repository import GLib, Gst, GstApp, GstRtspServer
import numpy as np

W, H, PORT = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
FPS, CELL, BITS = 30, 16, 48
KBPS = 6000 if W < 3000 else 20000
# Another encoder can be given, to see whether the stream makes a difference to the decoder.
ENCODER = os.environ.get("ENCODER", f"x264enc tune=zerolatency speed-preset=veryfast bitrate={KBPS} key-int-max=60")
PAY = "h265parse ! rtph265pay" if "265" in ENCODER else "h264parse ! rtph264pay"
Gst.init(None)


def pattern(n):
    p = Gst.parse_launch(f"videotestsrc num-buffers={n} pattern=smpte horizontal-speed=8 ! "
                         f"video/x-raw,format=I420,width={W},height={H},framerate=30/1 ! appsink name=s sync=false")
    p.set_state(Gst.State.PLAYING); s, out = p.get_by_name("s"), []
    rng = np.random.default_rng(1)
    noise = rng.integers(0, 9, W * H, dtype=np.uint8)
    for i in range(n):
        b = s.emit("pull-sample").get_buffer()
        a = np.frombuffer(b.extract_dup(0, b.get_size()), np.uint8).copy()
        a[: W * H] = np.clip(a[: W * H].astype(np.int16) + np.roll(noise, i * 7919), 0, 255).astype(np.uint8)
        out.append(a)
    p.set_state(Gst.State.NULL)
    return out


def stamp(a, us):
    y = a[: W * H].reshape(H, W)
    for b in range(BITS):
        y[:CELL, b * CELL:(b + 1) * CELL] = 235 if us >> b & 1 else 16


class Factory(GstRtspServer.RTSPMediaFactory):
    frames = pattern(30)

    def do_create_element(self, url):
        return Gst.parse_launch(
            f"( appsrc name=src is-live=true format=time caps=video/x-raw,format=I420,width={W},height={H},framerate=30/1 ! "
            f"{ENCODER} ! "
            f"{PAY} name=pay0 pt=96 config-interval=-1 )")

    def do_configure(self, media):
        src = media.get_element().get_child_by_name("src")
        threading.Thread(target=self.feed, args=(src,), daemon=True).start()

    def feed(self, src):
        start, i = time.monotonic(), 0
        while True:
            left = start + i / FPS - time.monotonic()
            if left > 0:
                time.sleep(left)
            a = self.frames[i % 30].copy()
            stamp(a, time.monotonic_ns() // 1000)
            buf = Gst.Buffer.new_wrapped(a.tobytes())
            buf.pts, buf.duration = i * Gst.SECOND // FPS, Gst.SECOND // FPS
            if src.emit("push-buffer", buf) != Gst.FlowReturn.OK:
                return
            i += 1


server = GstRtspServer.RTSPServer(); server.set_service(PORT)
server.get_mount_points().add_factory("/cam", Factory()); server.attach(None)
print("ready", flush=True)
GLib.MainLoop().run()
