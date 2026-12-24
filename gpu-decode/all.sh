#!/bin/bash
# Every way at 1080p and 4K, twice, the second time in reverse order. One at a time: they would disturb each other.
cd "$(dirname "$0")"
r() { docker run --rm --gpus all -e NVIDIA_DRIVER_CAPABILITIES=all -v $PWD:/w:ro onlymechs-gst bash /w/run.sh "$@"; }
A="cpu-default gpu-default gpu-nodelay gpu-convert gpu-stay"
B="gpu-stay gpu-convert gpu-nodelay gpu-default cpu-default"
{ r 1920 1080 6 $A; r 3840 2160 6 $A; } > pass1.jsonl
{ r 3840 2160 6 $B; r 1920 1080 6 $B; } > pass2.jsonl
