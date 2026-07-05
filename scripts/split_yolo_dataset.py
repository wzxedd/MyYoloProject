from __future__ import annotations

import random
import shutil
from collections import defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SRC_IMAGES = ROOT / "images"
SRC_LABELS = ROOT / "labels"
OUT = ROOT / "dataset"
SEED = 42
VAL_RATIO = 0.2


def main() -> None:
    rng = random.Random(SEED)
    image_files = sorted(SRC_IMAGES.glob("*.*"))

    groups: dict[int, list[Path]] = defaultdict(list)
    for image_path in image_files:
        label_path = SRC_LABELS / f"{image_path.stem}.txt"
        if not label_path.exists():
            raise FileNotFoundError(f"Missing label for {image_path.name}")

        class_ids = []
        for line in label_path.read_text(encoding="utf-8").splitlines():
            parts = line.split()
            if parts:
                class_ids.append(int(parts[0]))
        if not class_ids:
            raise ValueError(f"Empty label file: {label_path.name}")

        primary_class = class_ids[0]
        groups[primary_class].append(image_path)

    splits = {"train": [], "val": []}
    for _, paths in sorted(groups.items()):
        shuffled = paths[:]
        rng.shuffle(shuffled)
        val_count = max(1, round(len(shuffled) * VAL_RATIO))
        splits["val"].extend(shuffled[:val_count])
        splits["train"].extend(shuffled[val_count:])

    for split_name, paths in splits.items():
        (OUT / "images" / split_name).mkdir(parents=True, exist_ok=True)
        (OUT / "labels" / split_name).mkdir(parents=True, exist_ok=True)

        for old in (OUT / "images" / split_name).glob("*"):
            old.unlink()
        for old in (OUT / "labels" / split_name).glob("*"):
            old.unlink()

        for image_path in sorted(paths):
            label_path = SRC_LABELS / f"{image_path.stem}.txt"
            shutil.copy2(image_path, OUT / "images" / split_name / image_path.name)
            shutil.copy2(label_path, OUT / "labels" / split_name / label_path.name)

    data_yaml = OUT / "data.yaml"
    data_yaml.write_text(
        "\n".join(
            [
                "path: C:/Users/未知丑/Desktop/seal/dataset",
                "train: images/train",
                "val: images/val",
                "",
                "names:",
                "  0: black_seal",
                "  1: defect",
                "  2: seal",
                "",
            ]
        ),
        encoding="utf-8",
    )

    print(f"train images: {len(splits['train'])}")
    print(f"val images: {len(splits['val'])}")
    for split_name in ("train", "val"):
        class_counts: dict[int, int] = defaultdict(int)
        for image_path in splits[split_name]:
            label_path = SRC_LABELS / f"{image_path.stem}.txt"
            seen = set()
            for line in label_path.read_text(encoding="utf-8").splitlines():
                parts = line.split()
                if parts:
                    seen.add(int(parts[0]))
            for class_id in seen:
                class_counts[class_id] += 1
        summary = ", ".join(f"class {k}: {class_counts[k]}" for k in sorted(class_counts))
        print(f"{split_name} class image counts: {summary}")


if __name__ == "__main__":
    main()
