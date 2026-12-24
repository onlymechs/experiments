#!/bin/bash
# Decoding 900 frames as fast as possible, with no clock (inside the container).
for wh in "1920 1080 6000" "3840 2160 20000"; do set -- $wh
gst-launch-1.0 -q videotestsrc num-buffers=900 pattern=smpte horizontal-speed=8 ! video/x-raw,format=I420,width=$1,height=$2,framerate=30/1 ! x264enc tune=zerolatency speed-preset=veryfast bitrate=$3 key-int-max=60 ! h264parse ! matroskamux ! filesink location=/tmp/$2.mkv
for d in avdec_h264 "avdec_h264 max-threads=1" nvh264dec; do python3 - "$2" "$d" <<'P'
import sys,time,gi; gi.require_version("Gst","1.0"); from gi.repository import Gst; Gst.init(None)
p=Gst.parse_launch(f"filesrc location=/tmp/{sys.argv[1]}.mkv ! matroskademux ! h264parse ! {sys.argv[2]} ! fakesink sync=false"); 
p.set_state(Gst.State.PAUSED); p.get_state(10*Gst.SECOND); t=time.monotonic(); c=time.process_time(); p.set_state(Gst.State.PLAYING)
p.get_bus().timed_pop_filtered(40*Gst.SECOND, Gst.MessageType.EOS|Gst.MessageType.ERROR); w=time.monotonic()-t
print(sys.argv[1],sys.argv[2],round(900/w),"fps",round(1000*w/900,2),"ms/frame; CPU cores used",round((time.process_time()-c)/w,1)); p.set_state(Gst.State.NULL)
P
done; done
