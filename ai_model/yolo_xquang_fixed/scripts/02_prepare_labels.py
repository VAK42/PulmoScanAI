import pandas as pd
from pathlib import Path
from PIL import Image
import random
import argparse
import shutil


def main():

    parser = argparse.ArgumentParser()
    parser.add_argument("--csv_path", required=True)
    parser.add_argument("--image_dir", required=True)
    parser.add_argument("--output_dir", required=True)

    args = parser.parse_args()

    df = pd.read_csv(args.csv_path)

    image_dir = Path(args.image_dir)
    out = Path(args.output_dir)

    train_img = out / "images/train"
    val_img = out / "images/val"

    train_lbl = out / "labels/train"
    val_lbl = out / "labels/val"

    for p in [train_img, val_img, train_lbl, val_lbl]:
        p.mkdir(parents=True, exist_ok=True)

    rows = list(df.iterrows())
    random.shuffle(rows)

    split = int(0.8 * len(rows))

    for i, (_, row) in enumerate(rows):

        img_name = row["study_id"]
        img_path = image_dir / img_name

        if not img_path.exists():
            continue

        img = Image.open(img_path)
        W, H = img.size

        x = row["x"]
        y = row["y"]
        d = row["size"]

        x1 = x - d / 2
        y1 = y - d / 2
        x2 = x + d / 2
        y2 = y + d / 2

        xc = ((x1 + x2) / 2) / W
        yc = ((y1 + y2) / 2) / H
        bw = (x2 - x1) / W
        bh = (y2 - y1) / H

        if i < split:
            img_out = train_img
            lbl_out = train_lbl
        else:
            img_out = val_img
            lbl_out = val_lbl

        shutil.copy(img_path, img_out / img_name)

        with open(lbl_out / img_name.replace(".png", ".txt"), "w") as f:
            f.write(f"0 {xc} {yc} {bw} {bh}\n")

    print("✅ JSRT dataset prepared")


if __name__ == "__main__":
    main()