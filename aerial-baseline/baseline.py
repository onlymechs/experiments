# SPDX-License-Identifier: AGPL-3.0-only
"""COCO-trained YOLO on VisDrone's validation images, without any training: how much does it find, by size?

    python baseline.py yolo11s 1280        # model, image size
"""
import glob, json, os, sys, time

import numpy as np
from PIL import Image
from pycocotools.coco import COCO
from pycocotools.cocoeval import COCOeval
from ultralytics import YOLO

model_name, imgsz = sys.argv[1], int(sys.argv[2])
ROOT = "/data/VisDrone2019-DET-val"
# VisDrone's category -> COCO's class index. Both kinds of people are "person"; a van counts as a car.
MAP = {1: 0, 2: 0, 3: 1, 4: 2, 5: 2, 6: 7, 9: 5, 10: 3}
NAMES = {0: "person", 1: "bicycle", 2: "car", 3: "motorcycle", 5: "bus", 7: "truck"}

images, anns, files = [], [], sorted(glob.glob(f"{ROOT}/images/*.jpg"))
for i, f in enumerate(files):
    w, h = Image.open(f).size
    images.append({"id": i, "width": w, "height": h})
    for line in open(f"{ROOT}/annotations/{os.path.basename(f)[:-3]}txt"):
        x, y, bw, bh, score, cat = [int(v) for v in line.strip().strip(",").split(",")][:6]
        if bw <= 0 or bh <= 0:
            continue
        keep = score == 1 and cat in MAP
        # Regions to ignore, and kinds COCO doesn't have (tricycles...), count neither for nor against any class.
        for c in [MAP[cat]] if keep else NAMES:
            anns.append({"id": len(anns) + 1, "image_id": i, "category_id": c, "bbox": [x, y, bw, bh],
                         "area": bw * bh, "iscrowd": 0 if keep else 1})
gt = COCO()
gt.dataset = {"images": images, "annotations": anns, "categories": [{"id": k, "name": v} for k, v in NAMES.items()]}
gt.createIndex()

model, found, ms = YOLO(f"/data/{model_name}.pt"), [], []
for i, f in enumerate(files):
    r = model.predict(f, imgsz=imgsz, conf=0.001, max_det=500, classes=list(NAMES), half=True, device=0, verbose=False)[0]
    if i >= 20:
        ms.append(sum(r.speed.values()))
    for (x1, y1, x2, y2), s, c in zip(r.boxes.xyxy.tolist(), r.boxes.conf.tolist(), r.boxes.cls.tolist()):
        found.append({"image_id": i, "category_id": int(c), "bbox": [x1, y1, x2 - x1, y2 - y1], "score": s})

ev = COCOeval(gt, gt.loadRes(found), "bbox")
ev.params.maxDets = [1, 10, 500]
ev.evaluate(); ev.accumulate()
P, R = ev.eval["precision"], ev.eval["recall"]  # P: [IoU, recall, class, area, maxDets]; R: [IoU, class, area, maxDets]


def ap(area, cls=slice(None), iou=slice(0, 1)):
    v = P[iou, :, cls, area, 2]; v = v[v > -1]
    return round(float(v.mean()), 3) if v.size else None


real = [a for a in anns if not a["iscrowd"]]
size = lambda a: "small" if a["area"] < 32**2 else "medium" if a["area"] < 96**2 else "large"
print(json.dumps({
    "model": model_name, "imgsz": imgsz, "images": len(files), "objects": len(real),
    "objects_by_size": {s: sum(size(a) == s for a in real) for s in ("small", "medium", "large")},
    "map50": ap(0), "map50_95": ap(0, iou=slice(None)),
    "map50_by_size": {"small": ap(1), "medium": ap(2), "large": ap(3)},
    "map50_by_class": {NAMES[c]: ap(0, k) for k, c in enumerate(ev.params.catIds)},
    "ms_per_image_median": round(float(np.median(ms)), 1)}), flush=True)
