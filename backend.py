"""Backend: loads the saved model, prepares a photo, predicts and draws Grad-CAM.
No user-interface code lives here, so it can be tested and explained on its own."""
import json
from pathlib import Path

import matplotlib
import numpy as np
import torch
import torch.nn as nn
from PIL import Image, ImageOps
from torchvision import models, transforms

MODEL_PATH = Path("models/resnet18.pt")
CLASSES_PATH = Path("models/classes.json")
IMG_SIZE = 224
MEAN, STD = [0.485, 0.456, 0.406], [0.229, 0.224, 0.225]
_to_tensor = transforms.Compose([transforms.ToTensor(), transforms.Normalize(MEAN, STD)])


def files_exist():
    return MODEL_PATH.exists() and CLASSES_PATH.exists()


def load_model():
    """Load the fine-tuned ResNet18 and the class names. Never trains anything."""
    classes = json.loads(CLASSES_PATH.read_text(encoding="utf-8"))
    model = models.resnet18(weights=None)
    model.fc = nn.Linear(model.fc.in_features, len(classes))
    model.load_state_dict(torch.load(MODEL_PATH, map_location="cpu"))
    model.eval()
    return model, classes


def prepare_image(source):
    """source: an uploaded file or a file path. Returns an upright RGB image of 224 x 224 pixels,
    the same size the model was trained on."""
    img = ImageOps.exif_transpose(Image.open(source)).convert("RGB")
    return img.resize((IMG_SIZE, IMG_SIZE), Image.LANCZOS)


def predict(model, img):
    """Returns {"index": predicted class, "probs": probability of every class, "cam": Grad-CAM map (0 to 1)}."""
    store = {}
    layer = model.layer4[-1]

    def save(module, inp, out):
        store["act"] = out
        out.register_hook(lambda g: store.__setitem__("grad", g))

    handle = layer.register_forward_hook(save)
    model.zero_grad()
    out = model(_to_tensor(img).unsqueeze(0))
    handle.remove()
    probs = torch.softmax(out, dim=1)[0].detach().numpy()
    idx = int(out.argmax(1))
    out[0, idx].backward()
    weights = store["grad"].mean(dim=(2, 3), keepdim=True)
    cam = torch.relu((weights * store["act"]).sum(dim=1))[0].detach().numpy()
    cam = (cam - cam.min()) / (cam.max() - cam.min() + 1e-8)
    return {"index": idx, "probs": probs, "cam": cam}


def heatmap_overlay(img, cam, alpha=0.45):
    """Paint the Grad-CAM map over the photo (red = where the model looked)."""
    heat = np.asarray(Image.fromarray((cam * 255).astype(np.uint8)).resize(img.size, Image.BILINEAR)) / 255.0
    colored = (matplotlib.colormaps["jet"](heat)[..., :3] * 255).astype(np.uint8)
    return Image.fromarray((np.asarray(img) * (1 - alpha) + colored * alpha).astype(np.uint8))


def plant_color_share(img):
    """Share of pixels (0 to 1) whose colour looks like a leaf: yellow-green to green, clearly coloured, not too dark.
    A rough check for 'is this even a plant photo?'. It cannot tell rice from other plants."""
    hsv = np.asarray(img.convert("HSV"), dtype=np.float32) / 255.0
    hue, sat, val = hsv[..., 0] * 360, hsv[..., 1], hsv[..., 2]
    return float(((hue >= 45) & (hue <= 160) & (sat >= 0.25) & (val >= 0.15)).mean())
