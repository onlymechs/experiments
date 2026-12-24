#!/bin/bash
# run.sh WIDTH HEIGHT SECONDS WAY...   (inside the container, with this folder at /w)
export GST_CUDA_NVRTC_LIBNAME=libnvrtc.so.12  # GStreamer looks for libnvrtc.so, which only the full CUDA toolkit has
cd /w; W=$1; H=$2; S=$3; shift 3
python3 sender.py $W $H 8554 > /tmp/s 2>&1 & until grep -q ready /tmp/s; do sleep .2; done
for w in "$@"; do timeout 40 python3 receiver.py $w 8554 $S 2>&1 | tail -3; sleep 1; done
