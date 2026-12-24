# GPU against CPU decoding

`sender.py` stands in for a network camera: H.264 over RTSP, with the current time drawn into every frame. `receiver.py`
decodes it one way, reads the time back and reports the delay, the decoder's own time and the CPU use.

```bash
docker build -t onlymechs-gst .
./all.sh             # every way at 1080p and 4K, twice; about 4 minutes; overwrites pass1.jsonl and pass2.jsonl
docker run --rm --gpus all -e NVIDIA_DRIVER_CAPABILITIES=all -v "$PWD":/w:ro onlymechs-gst bash /w/raw_speed.sh
```

**Change the driver version first:** the `595-server` packages in the `Dockerfile` must match the driver on your machine.

| Name | Meaning |
| --- | --- |
| `cpu-default` | Decoded and converted on the CPU |
| `gpu-default` | Decoded on the GPU, copied back, converted on the CPU |
| `gpu-nodelay` | The same with `max-display-delay=0`, which made no difference |
| `gpu-convert` | Decoded and converted on the GPU, then copied back |
| `gpu-stay` | The same, but left in GPU memory; its delay isn't measured |

To see the held frame: `decoder_median_ms` is about 33.5 for `gpu-default` at 30 fps, one frame, although `raw_speed.sh` shows
the GPU decoding a frame in 1.3 ms. GStreamer 1.28.2.
