#!/bin/bash
# Every way, twice, the second time in reverse order (on the host; needs the image from ../gpu-decode).
cd "$(dirname "$0")"
r() { docker run --rm --gpus all --device /dev/video0 -e NVIDIA_DRIVER_CAPABILITIES=all -v $PWD:/w:ro onlymechs-gst \
  bash -c 'for w in "$@"; do timeout 30 python3 /w/camera_delay.py $w '$S' 2>&1 | tail -2; done' _ "$@"; }
S=${1:-5}
r yuyv-1080p nv12-1080p mjpg-1080p-cpu mjpg-1080p-gpu mjpg-1080p60-cpu mjpg-4k-cpu mjpg-4k-gpu > pass1.jsonl
r mjpg-4k-gpu mjpg-4k-cpu mjpg-1080p60-cpu mjpg-1080p-gpu mjpg-1080p-cpu nv12-1080p yuyv-1080p > pass2.jsonl
