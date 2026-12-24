# YOLO11 on VisDrone, without training

Scores YOLO11 with its COCO weights on VisDrone's 548 validation images, by object size and by class, with COCO's evaluation.

```bash
docker build -t onlymechs-yolo .
mkdir -p data && cd data
R=https://github.com/ultralytics/assets/releases/download
curl -LO $R/v0.0.0/VisDrone2019-DET-val.zip && unzip -q VisDrone2019-DET-val.zip
curl -LO $R/v8.4.0/yolo11s.pt && cd ..
docker run --rm --gpus all --ipc=host -v "$PWD":/w:ro -v "$PWD/data":/data onlymechs-yolo python /w/baseline.py yolo11s 1280
```

The results used PyTorch 2.14.1 (CUDA 12.6) and Ultralytics 8.4.254. How VisDrone's classes map to COCO's is at the top of
`baseline.py`. Check [VisDrone's terms](https://github.com/VisDrone/VisDrone-Dataset) before using its images.

This folder is under the [AGPL-3.0](LICENSE).
