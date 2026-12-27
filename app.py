"""Frontend: mobile-style home screen in Bangla and English. All model work is done by backend.py.
Run with:  streamlit run app.py"""
import csv
import html
import io
import json
from datetime import datetime
from pathlib import Path

import pandas as pd
import streamlit as st
from PIL import Image, ImageOps

import backend
import weather

# ---------- things you can edit ----------
DEFAULT_LANG = "bn"                 # "bn" = Bangla, "en" = English
LAYOUT = "centered"                 # "centered" looks like a phone app, "wide" fills the screen
TEAM = "Tarin Sultana Ishpa · Jannatul Nayeem Sumi"
DATASET_CREDIT = "RiceLeafBD (write the authors and licence from the dataset page)"
HELPLINE = "16123"                  # agriculture call-centre number. Check it before you show it, or set ""
MIN_PLANT_SHARE = 0.08              # less leaf-coloured area than this triggers the "does not look like a leaf" warning
SAMPLE_DIR = Path("sample_images")
RESULTS_CSV = Path("results.csv")
CONFUSION_CSV = Path("confusion_matrix.csv")
ADVICE_JSON = Path("advice.json")   # what to do for each disease. Fill it from BRRI / DAE pages (see README)
# keys must match the folder names of the dataset
CLASS_COLORS = {"Bacterial Leaf Blight": "#C62828", "Brown Spot": "#8D6E63",
                "Healthy Leaf": "#2E7D32", "Tungro Virus": "#A85F00"}
FALLBACK_COLORS = ["#1E88E5", "#8E24AA", "#00897B", "#6D4C41"]
# -----------------------------------------

TXT = {
    "bn": {
        "title": "ধানপাতা ডাক্তার",
        "headline": "ধানের পাতার ছবি দিন, সম্ভাব্য রোগ জানুন",
        "sub": "দিনের আলোতে তোলা পাতার স্পষ্ট ও সোজা ছবি দিন",
        "steps_title": "সহজ ৩ ধাপে রোগ পরীক্ষা",
        "steps": ["১. একটি পাতার ছবি দিন", "২. কয়েক সেকেন্ড অপেক্ষা", "৩. ফল ও হিটম্যাপ দেখুন"],
        "camera": "📷 ছবি তুলুন", "gallery": "🖼️ গ্যালারি",
        "cam_label": "পাতার ছবি তুলুন", "up_label": "পাতার ছবি বেছে নিন",
        "tips": [("🍃", "একটি পাতা"), ("☀️", "দিনের আলো"), ("🔍", "কাছ থেকে")],
        "samples": "🌾 নমুনা ছবি দিয়ে দেখুন", "use": "দেখুন", "sample_credit": "নমুনা: {c}",
        "result": "ফলাফল", "your_photo": "আপনার ছবি", "heatmap": "হিটম্যাপ: লাল অংশে মডেল বেশি নজর দিয়েছে",
        "conf": "মডেলের নিশ্চয়তা", "all": "সব ক্লাসের সম্ভাবনা",
        "low": "নিশ্চয়তা কম। আরও কাছ থেকে, একটিমাত্র পাতার স্পষ্ট ছবি দিয়ে দেখুন।",
        "not_leaf": "ছবিটি পাতার মতো মনে হচ্ছে না (পাতার রং খুব কম)। শুধু ধানের পাতার স্পষ্ট ছবি দিন।",
        "show_anyway": "তবুও ফল দেখুন",
        "only_rice": "মডেল শুধু ৪টি ক্লাস চেনে। ধানের পাতা ছাড়া অন্য ছবি দিলেও সে কোনো একটা রোগ বলবে, যা ভুল।",
        "advice_title": "🌱 করণীয়", "advice_source": "সূত্র: {s}",
        "download": "⬇️ ফল ডাউনলোড (CSV)",
        "disclaimer": "এটি প্রাথমিক ধারণা, চূড়ান্ত রোগ নির্ণয় নয়। ওষুধ দেওয়ার আগে উপজেলা কৃষি অফিসারের পরামর্শ নিন",
        "call": " অথবা {n} নম্বরে কল করুন।",
        "privacy": "🔒 এই অ্যাপ আপনার ছবি সেভ করে রাখে না।",
        "credit": "ডেটা: {c}",
        "tabs": ["🏠 মূল পাতা", "🧠 কীভাবে কাজ করে", "📊 মডেল ও ডেটা", "🌦️ আবহাওয়া"],
        "how": [("১ · ছবি আসে", "ছবি সোজা করে ২২৪×২২৪ পিক্সেলে ছোট করা হয়। মডেল এই মাপেই শিখেছে।"),
                ("২ · মডেল সিদ্ধান্ত নেয়", "ImageNet-এ শেখা ResNet18 নেটওয়ার্ককে ধানের পাতার ছবিতে আবার প্রশিক্ষণ দেওয়া হয়েছে। সে প্রতিটি ক্লাসের সম্ভাবনা দেয়।"),
                ("৩ · হিটম্যাপ ব্যাখ্যা করে", "Grad-CAM দেখায় ছবির কোন অংশ উত্তরের দিকে ঠেলেছে। লাল মানে \"এখানে নজর দিয়েছে\"।")],
        "good": "জেনে রাখুন",
        "good_list": ["নিশ্চয়তা হলো মডেলের নিজের স্কোর। উত্তর ঠিক হওয়ার গ্যারান্টি নয়।",
                      "হিটম্যাপ মোটা। লাল অংশ পাতায় না পড়ে পেছনে পড়লে উত্তরে সাবধান থাকুন।",
                      "মডেল শুধু RiceLeafBD ডেটায় শিখেছে।",
                      "\"পাতার মতো মনে হচ্ছে না\" সতর্কতা শুধু রং দেখে। এটি অন্য গাছ বা সবুজ জিনিস ধরতে পারে না।"],
        "audit": "প্রশিক্ষণের আগে ডেটা যাচাই",
        "metrics": ["মোট ফাইল", "আলাদা ছবি", "লেবেল-দ্বন্দ্বের গ্রুপ", "ব্যবহৃত ক্লিন ছবি"],
        "audit_note": "একই ফাইল দুই রোগের ফোল্ডারে থাকলে সেগুলো বাদ দেওয়া হয়েছে। দেখতে প্রায় একই রকম ছবিগুলো সবসময় একই ভাগে (train/val/test) রাখা হয়েছে।",
        "test": "পরীক্ষার ফল (test set)",
        "test_note": "Macro F1 প্রতিটি ক্লাসকে সমান গুরুত্ব দেয়। test set শুধু একবারই ব্যবহার হয়েছে।",
        "no_results": "`results.csv` অ্যাপের পাশে রাখলে এখানে ফলের টেবিল দেখা যাবে।",
        "cm_title": "কোন রোগ কোনটার সাথে গুলিয়ে যায়",
        "cm_how": "সারি = আসল রোগ, কলাম = মডেলের উত্তর। কর্ণে (সবুজ) সংখ্যা সঠিক, বাইরে (লাল) সংখ্যা ভুল।",
        "cm_corner": "আসল ↓ / উত্তর →",
        "cm_most": "সবচেয়ে বেশি গুলিয়েছে: {a} ও {b} (মোট {n}টি ছবি)।",
        "cm_none": "test set-এ কোনো ভুল হয়নি।",
        "cm_recall": "প্রতি রোগে কতটা ঠিক চেনা হয়েছে:",
        "cm_note": "ResNet18, test set ({n}টি ছবি)।",
        "cm_missing": "`confusion_matrix.csv` অ্যাপের পাশে রাখলে এখানে ম্যাট্রিক্স দেখা যাবে।",
        "w_title": "আবহাওয়া", "w_pick": "জায়গা বেছে নিন", "w_btn": "আবহাওয়া দেখুন", "w_now": "এখন",
        "w_temp": "তাপমাত্রা (°C)", "w_hum": "আর্দ্রতা (%)", "w_rain": "বৃষ্টি এখন (মিমি)", "w_wind": "বাতাস (কিমি/ঘণ্টা)",
        "w_days": "আগামী ৩ দিন", "w_cols": ["তারিখ", "সর্বোচ্চ °C", "সর্বনিম্ন °C", "বৃষ্টি (মিমি)", "বৃষ্টির সম্ভাবনা %"],
        "w_err": "আবহাওয়ার তথ্য আনা যায়নি। ইন্টারনেট সংযোগ দেখে আবার চেষ্টা করুন।",
        "w_note": "তথ্য: Open-Meteo (বিভাগীয় শহরের আনুমানিক অবস্থান)। এটি শুধু আবহাওয়ার তথ্য, রোগের পূর্বাভাস নয়।",
        "w_places": {"Dhaka": "ঢাকা", "Chattogram": "চট্টগ্রাম", "Rajshahi": "রাজশাহী", "Khulna": "খুলনা",
                     "Barishal": "বরিশাল", "Sylhet": "সিলেট", "Rangpur": "রংপুর", "Mymensingh": "ময়মনসিংহ"},
        "no_model": "মডেল ফাইল পাওয়া যায়নি। `models/resnet18.pt` ও `models/classes.json` অ্যাপের পাশে রাখুন (নোটবুক এগুলো বানায়)।",
        "names": {"Bacterial Leaf Blight": "ব্যাকটেরিয়াজনিত পাতা পোড়া", "Brown Spot": "বাদামী দাগ রোগ",
                  "Healthy Leaf": "সুস্থ পাতা", "Tungro Virus": "টুংরো রোগ"},
        "desc": {"Bacterial Leaf Blight": "ব্যাকটেরিয়াজনিত রোগ। সাধারণত পাতার কিনারা বরাবর হলদে থেকে সাদাটে ডোরা পড়ে এবং পাতার ডগা শুকিয়ে যায়।",
                 "Brown Spot": "ছত্রাকজনিত রোগ। পাতায় ছোট ডিম্বাকৃতির বাদামী দাগ দেখা যায়।",
                 "Healthy Leaf": "এই ছবিতে রোগের কোনো লক্ষণ পাওয়া যায়নি।",
                 "Tungro Virus": "ভাইরাসজনিত রোগ, পাতাফড়িং ছড়ায়। পাতা হলুদ থেকে কমলা হয় এবং গাছ খর্বাকৃতি হয়।"},
    },
    "en": {
        "title": "Rice Leaf Doctor",
        "headline": "Add a rice leaf photo, learn the likely disease",
        "sub": "Use a clear, straight photo taken in daylight",
        "steps_title": "Check a leaf in 3 easy steps",
        "steps": ["1. Add one leaf photo", "2. Wait a few seconds", "3. See result and heatmap"],
        "camera": "📷 Take a photo", "gallery": "🖼️ Gallery",
        "cam_label": "Take a photo of the leaf", "up_label": "Choose a leaf photo",
        "tips": [("🍃", "One leaf"), ("☀️", "Daylight"), ("🔍", "Close-up")],
        "samples": "🌾 Try a sample photo", "use": "Try", "sample_credit": "Samples: {c}",
        "result": "Result", "your_photo": "Your photo", "heatmap": "Heatmap: red = where the model looked",
        "conf": "Model confidence", "all": "All classes",
        "low": "Low confidence. Try a closer, clearer photo of a single leaf.",
        "not_leaf": "This photo does not look like a leaf (very little leaf colour). Please add a clear photo of a rice leaf only.",
        "show_anyway": "Show the result anyway",
        "only_rice": "The model knows only 4 classes. If you give it anything that is not a rice leaf it will still name a disease, and that answer is wrong.",
        "advice_title": "🌱 What to do", "advice_source": "Source: {s}",
        "download": "⬇️ Download result (CSV)",
        "disclaimer": "This is a first guess, not a final diagnosis. Ask your upazila agriculture officer before using any medicine",
        "call": " or call {n}.",
        "privacy": "🔒 This app does not save your photo.",
        "credit": "Data: {c}",
        "tabs": ["🏠 Home", "🧠 How it works", "📊 Model and data", "🌦️ Weather"],
        "how": [("1 · Photo in", "The photo is turned upright and resized to 224 x 224 pixels, the size the model learned from."),
                ("2 · Model decides", "A ResNet18 network, first trained on ImageNet and then fine-tuned on rice leaf photos, gives a probability for each class."),
                ("3 · Heatmap explains", "Grad-CAM paints the parts of the photo that pushed the model towards its answer. Red means \"looked here\".")],
        "good": "Good to know",
        "good_list": ["Confidence is the model's own score. It is not a guarantee that the answer is right.",
                      "The heatmap is coarse. If the red area sits on the background and not on the leaf, be careful.",
                      "The model was trained on the RiceLeafBD dataset only.",
                      "The \"does not look like a leaf\" warning checks colour only. It cannot catch other plants or green objects."],
        "audit": "Data check we did before training",
        "metrics": ["Files in dataset", "Different photos", "Label conflicts (groups)", "Clean photos used"],
        "audit_note": "Identical files filed under two different diseases were removed. Photos that look alike always stay on the same side of the train / validation / test split.",
        "test": "Test results",
        "test_note": "Macro F1 gives every class the same weight. The test set was used only once, at the end.",
        "no_results": "Put `results.csv` next to `app.py` to see the results table here.",
        "cm_title": "Which diseases get mixed up",
        "cm_how": "Rows = true disease, columns = the model's answer. Numbers on the diagonal (green) are correct, numbers off it (red) are mistakes.",
        "cm_corner": "true ↓ / answer →",
        "cm_most": "Most mixed up: {a} and {b} ({n} photos in total).",
        "cm_none": "No mistakes on the test set.",
        "cm_recall": "How much of each disease was recognised:",
        "cm_note": "ResNet18, test set ({n} photos).",
        "cm_missing": "Put `confusion_matrix.csv` next to `app.py` to see the matrix here.",
        "w_title": "Weather", "w_pick": "Choose a place", "w_btn": "Show weather", "w_now": "Now",
        "w_temp": "Temperature (°C)", "w_hum": "Humidity (%)", "w_rain": "Rain now (mm)", "w_wind": "Wind (km/h)",
        "w_days": "Next 3 days", "w_cols": ["Date", "Max °C", "Min °C", "Rain (mm)", "Rain chance %"],
        "w_err": "Could not get the weather. Check your internet connection and try again.",
        "w_note": "Data: Open-Meteo (approximate location of the division city). This is weather information only, not a disease forecast.",
        "w_places": {},
        "no_model": "Model files not found. Put `models/resnet18.pt` and `models/classes.json` next to `app.py` (the notebook creates them).",
        "names": {},
        "desc": {"Bacterial Leaf Blight": "A bacterial disease. Typical signs are yellow to whitish stripes along the leaf edges and drying leaf tips.",
                 "Brown Spot": "A fungal disease. Typical signs are small oval brown spots on the leaf.",
                 "Healthy Leaf": "No disease signs were found in this photo.",
                 "Tungro Virus": "A virus disease carried by leafhoppers. Typical signs are yellow to orange leaves and stunted plants."},
    },
}

st.set_page_config(page_title="Rice Leaf Doctor", page_icon="🌾", layout=LAYOUT)

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Hind+Siliguri:wght@400;500;600;700&display=swap');
.stApp, .stApp p, .stApp li, .stApp label, .stApp button, .stApp h1, .stApp h2, .stApp h3, .stApp h4
  {font-family: 'Hind Siliguri','Noto Sans Bengali','Nirmala UI','Segoe UI',sans-serif;}
.stApp {background: #F7F5EF; color: #1B2A1B;}
.block-container {max-width: 720px; padding-top: 4.5rem;}
.top {font-size: 1.35rem; font-weight: 700; color: #0B6B2F; padding-top: .35rem;}
.hero-icon {width: 96px; height: 96px; margin: 8px auto 14px; border-radius: 26px; background: #E7F3E9;
            border: 1px solid #CBE3CF; display: flex; align-items: center; justify-content: center; font-size: 48px;}
.hero-h {text-align: center; color: #0B6B2F; font-size: 2rem; font-weight: 700; line-height: 1.3; margin: 0 0 8px;}
.hero-s {text-align: center; color: #3E5143; font-size: 1.05rem; margin: 0 0 18px;}
.steps {background: #E7F3E9; border: 1px solid #CBE3CF; border-radius: 22px; padding: 14px 16px; margin: 6px 0 18px;}
.steps h4 {text-align: center; color: #0B6B2F; margin: 0 0 10px; font-size: 1.05rem;}
.steps-row {display: flex; gap: 10px; text-align: center;}
.steps-row div {flex: 1; font-size: .92rem; color: #2B3F30;}
.steps-row b {display: block; font-size: 1.8rem; margin-bottom: 4px;}
.stButton {width: 100% !important;}
.stButton button {width: 100% !important; border-radius: 16px; font-weight: 600;}
.st-key-btn_cam button, .st-key-btn_gal button {min-height: 3.9rem; font-size: 1.3rem !important; border-radius: 22px !important;
  box-shadow: 0 3px 10px rgba(11,107,47,.12);}
.st-key-lang_btn button {min-height: 2.6rem; border-radius: 999px !important; background: #E7F3E9; border: 1px solid #BFDDC4;
  color: #0B6B2F; font-weight: 700; font-size: 1.05rem;}
.tips {display: flex; gap: 10px; margin: 20px 0 4px;}
.tip {flex: 1; background: #fff; border: 1px solid #DCE8D5; border-radius: 18px; padding: 14px 6px; text-align: center;
      font-weight: 600; color: #1B2A1B; box-shadow: 0 2px 10px rgba(30,80,30,.06);}
.tip span {display: block; font-size: 1.9rem; margin-bottom: 4px;}
.st-key-samples [data-testid="stHorizontalBlock"] {flex-wrap: nowrap !important; gap: .5rem !important;}
.st-key-samples [data-testid="stColumn"], .st-key-samples [data-testid="column"]
  {min-width: 0 !important; flex: 1 1 0 !important; width: auto !important;}
.st-key-samples [data-testid="stColumn"] > div, .st-key-samples [data-testid="column"] > div
  {background: #fff; border: 1px solid #DCE8D5; border-radius: 18px; padding: 8px; box-shadow: 0 2px 8px rgba(30,80,30,.05);}
.st-key-samples img {border-radius: 12px;}
.st-key-samples button {min-height: 2.2rem !important; padding: .2rem .2rem !important; font-size: .95rem !important; border-radius: 12px !important;}
.st-key-samples [data-testid="stImageCaption"] {font-size: .8rem; text-align: center;}
.cap {text-align: center; color: #5F6F63; font-size: .85rem; margin-top: 6px;}
.sec {font-size: 1.15rem; font-weight: 700; color: #1B2A1B; margin: 22px 0 8px; text-align: center;}
.card {background: #fff; color: #1B2A1B; border: 1px solid #DCE8D5; border-radius: 18px; padding: 16px 20px;
       box-shadow: 0 2px 10px rgba(30,80,30,.06); margin-top: 12px;}
.card h3, .card h4, .card h5 {margin: 0 0 6px; color: #1B2A1B;} .card p, .card li {margin: 4px 0; color: #34493A;}
.card ul {margin: 4px 0 0; padding-left: 20px;}
.small {color: #5F6F63; font-size: .85rem; margin-top: 8px;}
.badge {display: inline-block; padding: 7px 18px; border-radius: 999px; font-weight: 700; font-size: 1.15rem; color: #fff;}
.conf {font-size: 2.3rem; font-weight: 800; line-height: 1.1; margin: 8px 0 0;} .conf small {font-size: .95rem; font-weight: 500; color: #5B6F60;}
.bar-row {display: flex; align-items: center; margin: 7px 0; font-size: .92rem; color: #1B2A1B;}
.bar-label {width: 190px;} .bar-pct {width: 62px; text-align: right;}
.bar-track {flex: 1; background: #EDF3E9; border-radius: 8px; height: 12px; overflow: hidden; margin: 0 10px;}
.bar-fill {height: 100%; border-radius: 8px;}
.warn {background: #FDF0DC; border: 1px solid #EBCF9B; color: #5E3A00; border-radius: 16px; padding: 12px 16px; font-size: .95rem; margin-top: 22px;}
.note {text-align: center; color: #4C5F51; font-size: .88rem; margin-top: 12px;}
.cm {width: 100%; border-collapse: separate; border-spacing: 4px; color: #1B2A1B;}
.cm th {font-weight: 600; font-size: .78rem; color: #4C5F51; padding: 4px 2px; text-align: center;}
.cm th.rh {text-align: right; padding-right: 8px;}
.cm td {text-align: center; font-weight: 700; font-size: 1.15rem; border-radius: 10px; padding: 12px 4px;}
.chip {display: inline-block; background: #E7F3E9; border: 1px solid #CBE3CF; border-radius: 999px; padding: 3px 12px;
       font-size: .85rem; margin: 3px 6px 3px 0; color: #1B2A1B;}
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)


@st.cache_resource
def get_model():
    return backend.load_model()


def wide_button(container, label, **kw):
    """A full-width button that works on older and newer Streamlit versions."""
    try:
        return container.button(label, width="stretch", **kw)
    except TypeError:
        return container.button(label, use_container_width=True, **kw)


def color_of(name, i):
    return CLASS_COLORS.get(name, FALLBACK_COLORS[i % len(FALLBACK_COLORS)])


def load_advice():
    try:
        return json.loads(ADVICE_JSON.read_text(encoding="utf-8")) if ADVICE_JSON.exists() else {}
    except Exception:
        return {}


def bars_html(classes, probs, t):
    rows = []
    for i in sorted(range(len(classes)), key=lambda k: -probs[k]):
        label = t["names"].get(classes[i], classes[i])
        rows.append(f'<div class="bar-row"><span class="bar-label">{label}</span>'
                    f'<div class="bar-track"><div class="bar-fill" style="width:{probs[i] * 100:.1f}%;'
                    f'background:{color_of(classes[i], i)}"></div></div><span class="bar-pct">{probs[i]:.1%}</span></div>')
    return "".join(rows)


def result_csv(origin_label, name, label, probs, classes, idx):
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["time", "source", "predicted_class", "predicted_name", "confidence"] + [f"p_{c}" for c in classes])
    writer.writerow([datetime.now().strftime("%Y-%m-%d %H:%M:%S"), origin_label, name, label, f"{probs[idx]:.4f}"]
                    + [f"{p:.4f}" for p in probs])
    return ("\ufeff" + buf.getvalue()).encode("utf-8")      # BOM so Excel shows Bangla correctly


def show_result(source, model, classes, t, lang, origin):
    img = backend.prepare_image(source)
    if backend.plant_color_share(img) < MIN_PLANT_SHARE:
        st.markdown(f'<div class="warn">⚠️ {t["not_leaf"]}</div>', unsafe_allow_html=True)
        if not st.checkbox(t["show_anyway"], key=f"anyway_{hash(img.tobytes())}"):
            return
    result = backend.predict(model, img)
    idx, probs = result["index"], result["probs"]
    name = classes[idx]
    label = t["names"].get(name, name)
    st.markdown(f'<div class="sec">{t["result"]}</div>', unsafe_allow_html=True)
    a, b = st.columns(2)
    a.image(img, caption=t["your_photo"])
    b.image(backend.heatmap_overlay(img, result["cam"]), caption=t["heatmap"])
    st.markdown(
        f'<div class="card"><span class="badge" style="background:{color_of(name, idx)}">{label}</span>'
        f'<p class="conf">{probs[idx]:.1%} <small>{t["conf"]}</small></p>'
        f'<p>{t["desc"].get(name, "")}</p></div>', unsafe_allow_html=True)
    if probs[idx] < 0.60:
        st.warning(t["low"])
    advice = load_advice().get(name, {})
    items = [html.escape(x) for x in (advice.get(lang) or [])]
    if items:
        source_line = (f'<p class="small">{t["advice_source"].format(s=html.escape(advice["source"]))}</p>'
                       if advice.get("source") else "")
        st.markdown(f'<div class="card"><h5>{t["advice_title"]}</h5><ul>{"".join(f"<li>{x}</li>" for x in items)}</ul>'
                    f'{source_line}</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="card"><h5>{t["all"]}</h5>{bars_html(classes, probs, t)}'
                f'<p class="small">{t["only_rice"]}</p></div>', unsafe_allow_html=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    st.download_button(t["download"], data=result_csv(origin, name, label, probs, classes, idx),
                       file_name=f"result_{stamp}.csv", mime="text/csv", key=f"dl_{stamp}")


def confusion_card(t):
    if not CONFUSION_CSV.exists():
        st.info(t["cm_missing"])
        return
    try:
        cm = pd.read_csv(CONFUSION_CSV, index_col=0)
        assert cm.shape[0] == cm.shape[1] and cm.shape[0] >= 2
        values = cm.values.astype(int)
    except Exception:
        st.info(t["cm_missing"])
        return
    names = [t["names"].get(c, c) for c in cm.columns]
    row_names = [t["names"].get(c, c) for c in cm.index]
    body = ""
    for i, row in enumerate(values):
        total = max(int(row.sum()), 1)
        cells = ""
        for j, v in enumerate(row):
            frac = v / total
            if i == j:
                alpha, rgb = 0.18 + 0.82 * frac, "11,107,47"
            elif v > 0:
                alpha, rgb = min(1.0, 0.25 + frac * 6), "198,40,40"
            else:
                alpha, rgb = 0.0, ""
            if alpha:
                cells += f'<td style="background:rgba({rgb},{alpha:.2f});color:{"#fff" if alpha > 0.55 else "#1B2A1B"}">{v}</td>'
            else:
                cells += f'<td style="background:#F3F6F1;color:#9AA89D">{v}</td>'
        body += f'<tr><th class="rh">{row_names[i]}</th>{cells}</tr>'
    head = "".join(f"<th>{n}</th>" for n in names)
    st.markdown(f'<div class="card"><table class="cm"><tr><th>{t["cm_corner"]}</th>{head}</tr>{body}</table>'
                f'<p class="small">{t["cm_how"]} {t["cm_note"].format(n=int(values.sum()))}</p></div>', unsafe_allow_html=True)

    pairs = [(int(values[i, j] + values[j, i]), i, j) for i in range(len(values)) for j in range(i + 1, len(values))]
    worst = max(pairs)
    st.markdown(t["cm_most"].format(a=names[worst[1]], b=names[worst[2]], n=worst[0]) if worst[0] else t["cm_none"])
    chips = "".join(f'<span class="chip">{row_names[i]}: {values[i, i] / max(values[i].sum(), 1):.0%}</span>'
                    for i in range(len(values)))
    st.markdown(f'<p class="small">{t["cm_recall"]}</p>{chips}', unsafe_allow_html=True)


# ---------- top bar: name and language ----------
st.session_state.setdefault("lang", DEFAULT_LANG)
lang = st.session_state["lang"]
t = TXT[lang]
top_left, top_right = st.columns([3, 1])
top_left.markdown(f'<div class="top">🌾 {t["title"]}</div>', unsafe_allow_html=True)
if wide_button(top_right, "EN" if lang == "bn" else "বাংলা", key="lang_btn"):
    st.session_state["lang"] = "en" if lang == "bn" else "bn"
    st.rerun()

if not backend.files_exist():
    st.error(t["no_model"])
    st.stop()

model, classes = get_model()
tab_home, tab_how, tab_data, tab_weather = st.tabs(t["tabs"])

# ---------- home ----------
with tab_home:
    st.markdown(f'<div class="hero-icon">🌾</div><div class="hero-h">{t["headline"]}</div>'
                f'<div class="hero-s">{t["sub"]}</div>', unsafe_allow_html=True)
    icons = ["📸", "⏳", "🔍"]
    steps = "".join(f"<div><b>{ic}</b>{x}</div>" for ic, x in zip(icons, t["steps"]))
    st.markdown(f'<div class="steps"><h4>💡 {t["steps_title"]}</h4><div class="steps-row">{steps}</div></div>',
                unsafe_allow_html=True)

    if wide_button(st, t["camera"], type="primary", key="btn_cam"):
        st.session_state["mode"] = "camera"
    if wide_button(st, t["gallery"], key="btn_gal"):
        st.session_state["mode"] = "gallery"

    mode, picked, origin = st.session_state.get("mode"), None, None
    if mode == "camera":
        picked, origin = st.camera_input(t["cam_label"]), "camera"
    elif mode == "gallery":
        picked, origin = st.file_uploader(t["up_label"], type=["jpg", "jpeg", "png"]), "upload"
    if picked is None and st.session_state.get("sample"):
        picked, origin = st.session_state["sample"], "sample"

    top_result = st.container()

    tips = "".join(f'<div class="tip"><span>{ic}</span>{x}</div>' for ic, x in t["tips"])
    st.markdown(f'<div class="tips">{tips}</div>', unsafe_allow_html=True)

    samples = sorted(SAMPLE_DIR.glob("*.jpg")) if SAMPLE_DIR.exists() else []
    if samples:
        st.markdown(f'<div class="sec">{t["samples"]}</div>', unsafe_allow_html=True)
        try:
            box = st.container(key="samples")
        except TypeError:
            box = st.container()
        with box:
            cols = st.columns(len(samples))
            for col, path in zip(cols, samples):
                key = path.stem.replace("_", " ")
                col.image(ImageOps.fit(ImageOps.exif_transpose(Image.open(path)).convert("RGB"), (400, 400)),
                          caption=t["names"].get(key, key))
                if wide_button(col, t["use"], key=f"use_{path.stem}"):
                    st.session_state["sample"] = str(path)
                    st.rerun()
        st.markdown(f'<div class="cap">{t["sample_credit"].format(c=DATASET_CREDIT)}</div>', unsafe_allow_html=True)

    bottom_result = st.container()
    if picked is not None:
        with (top_result if origin in ("camera", "upload") else bottom_result):
            show_result(picked, model, classes, t, lang, origin)

    call = t["call"].format(n=HELPLINE) if HELPLINE else "।" if lang == "bn" else "."
    st.markdown(f'<div class="warn">⚠️ {t["disclaimer"]}{call}</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="note">{t["privacy"]}<br>{"" if samples else t["credit"].format(c=DATASET_CREDIT) + "<br>"}{TEAM}</div>',
                unsafe_allow_html=True)

# ---------- how it works ----------
with tab_how:
    for head, body in t["how"]:
        st.markdown(f'<div class="card"><h3>{head}</h3><p>{body}</p></div>', unsafe_allow_html=True)
    st.markdown(f"**{t['good']}**")
    st.markdown("\n".join(f"- {x}" for x in t["good_list"]))

# ---------- model and data ----------
with tab_data:
    st.markdown(f"#### {t['audit']}")
    cols = st.columns(4)
    for col, label, value in zip(cols, t["metrics"], ["1,560", "1,451", "22", "1,429"]):
        col.metric(label, value)
    st.caption(t["audit_note"])
    st.markdown(f"#### {t['test']}")
    if RESULTS_CSV.exists():
        res = pd.read_csv(RESULTS_CSV, index_col=0)
        st.dataframe(res.style.format("{:.3f}"))
        if "test_macro_f1" in res.columns:
            st.bar_chart(res["test_macro_f1"], color="#0B6B2F")
        st.caption(t["test_note"])
    else:
        st.info(t["no_results"])
    st.markdown(f"#### {t['cm_title']}")
    confusion_card(t)

# ---------- weather ----------
with tab_weather:
    st.markdown(f"#### {t['w_title']}")
    place = st.selectbox(t["w_pick"], list(weather.PLACES), format_func=lambda k: t["w_places"].get(k, k))
    if wide_button(st, t["w_btn"], key="btn_weather"):
        try:
            st.session_state["weather"] = (place, weather.fetch(place))
        except Exception:
            st.session_state["weather"] = "error"
    shown = st.session_state.get("weather")
    if shown == "error":
        st.warning(t["w_err"])
    elif shown:
        data = shown[1]
        st.markdown(f"**{t['w_places'].get(shown[0], shown[0])} · {t['w_now']}**")
        c1, c2, c3, c4 = st.columns(4)
        c1.metric(t["w_temp"], data["now"]["temp"])
        c2.metric(t["w_hum"], data["now"]["humidity"])
        c3.metric(t["w_rain"], data["now"]["rain"])
        c4.metric(t["w_wind"], data["now"]["wind"])
        st.markdown(f"**{t['w_days']}**")
        table = pd.DataFrame([[d["date"], d["max"], d["min"], d["rain"], "-" if d["chance"] is None else str(d["chance"])]
                              for d in data["days"]], columns=t["w_cols"])
        st.dataframe(table, hide_index=True)
    st.caption(t["w_note"])
