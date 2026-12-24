FROM ubuntu:26.04
# libnvidia-*: NVIDIA's video libraries. They must match the host's driver version, and are only needed
# here because the host has the compute libraries alone (check: ls /usr/lib/x86_64-linux-gnu | grep nvcuvid).
# libnvrtc12: without it GStreamer has no cudaconvert.
RUN apt-get update && apt-get install -y --no-install-recommends \
    gstreamer1.0-tools gstreamer1.0-plugins-base gstreamer1.0-plugins-good gstreamer1.0-plugins-bad \
    gstreamer1.0-plugins-ugly gstreamer1.0-libav gir1.2-gst-rtsp-server-1.0 gir1.2-gst-plugins-base-1.0 \
    python3-gi python3-gst-1.0 python3-numpy v4l-utils \
    libnvidia-decode-595-server libnvidia-encode-595-server libnvrtc12 \
 && rm -rf /var/lib/apt/lists/*
