# Rice Leaf Disease Classification on RiceLeafBD

Duplicate-free evaluation and background-bias check for a 4-class rice leaf classifier
(Bacterial Leaf Blight, Brown Spot, Tungro Virus, Healthy Leaf), with a Streamlit demo.

**Team:** <name, student ID> / <name, student ID> / <name, student ID>

## Files
- `RiceLeafBD_Project.ipynb`: data pipeline, models, final test results, Grad-CAM (run top to bottom)
- `app.py`: the web page (Streamlit frontend: layout, colours, tabs)
- `backend.py`: model loading, prediction and Grad-CAM (loads `models/resnet18.pt`, never trains)
- `.streamlit/config.toml`: light green theme for the app (copy `config.toml` into a folder named `.streamlit`)
- `weather.py`: weather helper for the Weather tab (free Open-Meteo service, needs internet)
- `advice.json`: what to do for each disease. Empty on purpose: fill it from BRRI / DAE pages and write the source
- `confusion_matrix.csv`: test-set confusion matrix of ResNet18 (shown in the Model and data tab)
- `sample_images/`: four test photos (one per class) that the app offers as one-click samples
- `models/`: saved weights and `classes.json` (written by the notebook)
- `split_clean.csv`, `results.csv`: the exact split and the final scores (written by the notebook)

## Run the app (one command)
```
pip install -r requirements.txt
streamlit run app.py
```

## Reproduce the numbers
1. Unzip the dataset so that the folder `Original Images` sits next to the notebook.
2. Open `RiceLeafBD_Project.ipynb` in Colab with a GPU and run all cells. All seeds are fixed (`SEED = 42`).

## Create requirements.txt with exact versions
Run this in the same environment where the notebook and the app work:
```
pip freeze | grep -i -E "^(torch|torchvision|streamlit|scikit-learn|pandas|numpy|pillow|matplotlib|seaborn)==" > requirements.txt
```

## Results (fill from results.csv)
| Model | Test accuracy | Test macro F1 |
|---|---|---|
| | | |

## Dataset and code credits
- RiceLeafBD dataset: <citation from the dataset page>
- Pretrained weights: ImageNet (torchvision ResNet18, MobileNetV2)
- Any reused code: <link and what was reused>

## Who built what
<one short paragraph per member>

## advice.json format
For every disease write short points in Bangla (`bn`) and English (`en`) and the page you took them from (`source`).
Points stay hidden until you fill them. Do not write medicine names or doses unless the source page gives them.
```
"Brown Spot": {"bn": ["..."], "en": ["..."], "source": "BRRI Rice Knowledge Bank: <page title or link>"}
```
