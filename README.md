# OnlyMechs experiments

The scripts and raw results behind the log entries on [onlymechs.com](https://onlymechs.com). Shared as they are, so you can
check the numbers or repeat a test on your own hardware. If you get something different, please open an issue.

| Folder | Question | Log entry |
| --- | --- | --- |
| [`codec-latency`](codec-latency/) | How long does a video codec hold on to a frame? | [Video codecs for robotics](https://onlymechs.com/log/video-codecs-latency/) |
| [`gpu-decode`](gpu-decode/) | Is decoding on the GPU faster than on the CPU? | [GPU video decoding made the delay worse](https://onlymechs.com/log/rtsp-gpu-pipeline/) |
| [`camera-delay`](camera-delay/) | How long does a USB camera's frame take to reach a program? | [A webcam frame spends 32 ms just arriving](https://onlymechs.com/log/brio-camera-delay/) |
| [`aerial-baseline`](aerial-baseline/) | How well does an untrained YOLO see from above? | [YOLO on aerial footage](https://onlymechs.com/log/yolo-aerial-visdrone/) |

Everything except `codec-latency` ran on Ubuntu 26.04.1 with a Threadripper 3960X and an RTX 2080 Ti (driver 595.112.07), in
Docker with the NVIDIA Container Toolkit.

Run the timing tests one at a time on an idle machine. They measure milliseconds, and anything else running gets in the way.

## Licence

MIT (see [`LICENSE`](LICENSE)), except `aerial-baseline`, which uses Ultralytics YOLO and is under the
[AGPL-3.0](aerial-baseline/LICENSE) like it. Datasets and model weights aren't included and have their own terms.
