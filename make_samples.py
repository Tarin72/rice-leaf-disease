"""Make sample_images/ on your laptop (no Colab needed).
Needs: split_clean.csv (from the notebook) and the dataset folder with the 4 class folders.
Usage:  python make_samples.py "path/to/Original Images"
It takes the first TEST photo of every class (photos the model never trained on)."""
import sys
from pathlib import Path

import pandas as pd
from PIL import Image, ImageOps

if len(sys.argv) != 2:
    sys.exit('Usage: python make_samples.py "path/to/Original Images"')
root = Path(sys.argv[1])
df = pd.read_csv("split_clean.csv")
out = Path("sample_images")
out.mkdir(exist_ok=True)
for label, d in df[df.split == "test"].groupby("label"):
    src = root / label / Path(d.iloc[0].path).name
    if not src.exists():
        sys.exit(f"Not found: {src}. Check the folder path.")
    img = ImageOps.exif_transpose(Image.open(src)).convert("RGB").resize((224, 224), Image.LANCZOS)
    img.save(out / f"{label.replace(' ', '_')}.jpg", quality=95)
    print("saved", out / f"{label.replace(' ', '_')}.jpg")
