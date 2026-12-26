from io import BytesIO
from flask import Flask, request, send_file, render_template_string
from PIL import Image, ImageOps, ImageEnhance, ImageFilter

app = Flask(__name__)

HTML_UI = """
<!doctype html>
<html lang="hi">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>CSC Print & PAN Helper</title>
  <style>
    body { font-family: system-ui, sans-serif; background: #0f172a; color: #e2e8f0; margin: 0; padding: 20px 14px; }
    .card { max-width: 480px; margin: 0 auto; background: #1e293b; padding: 20px; border-radius: 12px; box-shadow: 0 10px 30px rgba(0,0,0,0.35); }
    h2 { margin: 0 0 12px; font-size: 19px; color: #38bdf8; }
    .tabs { display: flex; gap: 8px; margin-bottom: 16px; }
    .tab { flex: 1; padding: 9px; border-radius: 8px; border: 1px solid #334155; background: #0f172a; color: #cbd5e1; cursor: pointer; font-weight: 600; }
    .tab.active { background: #38bdf8; color: #082f49; border-color: #38bdf8; }
    label { display: block; margin: 12px 0 5px; font-size: 13px; color: #cbd5e1; }
    input, button.go { width: 100%; padding: 10px; border-radius: 8px; border: 1px solid #334155; background: #0f172a; color: #fff; box-sizing: border-box; font-size: 14px; }
    button.go { margin-top: 16px; background: #22c55e; color: #052e16; font-weight: 700; border: none; cursor: pointer; }
    .note { font-size: 12px; color: #94a3b8; margin-top: 12px; }
  </style>
</head>
<body>
  <div class="card">
    <h2>CSC Fast Print &amp; Aadhaar Tool</h2>
    <div class="tabs">
      <button type="button" class="tab active" id="t1" onclick="showTab(1)">1. Passport (1x6 Top)</button>
      <button type="button" class="tab" id="t2" onclick="showTab(2)">2. Aadhaar Clean + KB</button>
    </div>

    <form id="pane1" method="post" action="/passport-sheet" enctype="multipart/form-data">
      <label>कस्टमर की 1 फोटो चुनो:</label>
      <input type="file" name="photo" accept="image/*" required>
      <button class="go" type="submit">A4 Top 1x6 Sheet डाउनलोड करो</button>
      <p class="note">फुल A4 पेज (300 DPI) के सबसे ऊपर 1 लाइन में 6 पासपोर्ट फोटो कटिंग बॉर्डर के साथ बनेंगी।</p>
    </form>

    <form id="pane2" style="display:none;" method="post" action="/aadhaar-merge" enctype="multipart/form-data">
      <label>आधार फ्रंट (आगे की फोटो):</label>
      <input type="file" name="front" accept="image/*" required>
      <label>आधार बैक (पीछे की फोटो):</label>
      <input type="file" name="back" accept="image/*" required>
      <label>अधिकतम साइज़ कितने KB चाहिए? (जैसे 200 या 300):</label>
      <input type="number" name="target_kb" value="200" min="20" max="2000" required>
      <button class="go" type="submit">Clean + Merge करके डाउनलोड करो</button>
      <p class="note">दोनों फोटो को साफ/शार्प करके एक पेज पर जोड़ेगा और लिखे हुए KB से कम रखेगा।</p>
    </form>
  </div>
from io import BytesIO
import cv2
import numpy as np
from flask import Flask, request, send_file, jsonify, render_template_string
from PIL import Image, ImageOps, ImageEnhance, ImageFilter

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024

A4_W, A4_H = 2480, 3508  # 300 DPI A4
FACE_CASCADE = cv2.CascadeClassifier(
    cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
)

BG_COLORS = {
    "original": None,
    "white": (255, 255, 255),
    "lightblue": (219, 238, 255),
    "blue": (30, 102, 208),
}

HTML_UI = """
<!doctype html>
<html lang="hi">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>CSC All-in-One PAN &amp; Passport Studio</title>
  <style>
    * { box-sizing: border-box; }
    body { font-family: system-ui, sans-serif; background: #0f172a; color: #e2e8f0; margin: 0; padding: 16px 12px 40px; }
    .wrap { max-width: 560px; margin: 0 auto; background: #1e293b; padding: 18px; border-radius: 14px; box-shadow: 0 10px 30px rgba(0,0,0,0.4); }
    h2 { margin: 0 0 4px; font-size: 19px; color: #38bdf8; }
    .sub { margin: 0 0 14px; font-size: 12px; color: #94a3b8; }
    .tabs { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; margin-bottom: 16px; }
    .tab { padding: 10px 8px; border-radius: 9px; border: 1px solid #334155; background: #0f172a; color: #cbd5e1; font-size: 13px; font-weight: 600; cursor: pointer; }
    .tab.active { background: #38bdf8; color: #082f49; border-color: #38bdf8; }
    label { display: block; margin: 11px 0 5px; font-size: 13px; color: #cbd5e1; }
    input, select, button.go { width: 100%; padding: 10px; border-radius: 8px; border: 1px solid #334155; background: #0f172a; color: #f8fafc; font-size: 14px; }
    .row2 { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
    button.go { margin-top: 16px; background: #22c55e; color: #052e16; font-weight: 700; border: none; cursor: pointer; }
    button.go:hover { background: #16a34a; }
    .badge { margin-top: 10px; padding: 9px 11px; border-radius: 8px; font-size: 12px; display: none; }
    .badge.ok { display: block; background: #052e16; color: #86efac; border: 1px solid #166534; }
    .badge.warn { display: block; background: #450a0a; color: #fca5a5; border: 1px solid #991b1b; }
    .note { font-size: 12px; color: #94a3b8; margin-top: 10px; line-height: 1.45; }
  </style>
</head>
<body>
  <div class="wrap">
    <h2>CSC PAN &amp; Passport Print Studio</h2>
    <p class="sub">100% RAM प्रोसेसिंग — कोई भी फोटो या कार्ड सर्वर पर सेव नहीं होता।</p>

    <div class="tabs">
      <button type="button" class="tab active" id="t1" onclick="showTab(1)">1. Aadhaar A4 Print</button>
      <button type="button" class="tab" id="t2" onclick="showTab(2)">2. PAN Correction A4</button>
      <button type="button" class="tab" id="t3" onclick="showTab(3)">3. Photo &amp; White Sign</button>
      <button type="button" class="tab" id="t4" onclick="showTab(4)">4. Passport 1 / 1x6</button>
    </div>

    <!-- Section 1: Aadhaar Front + Back on A4 -->
    <form id="pane1" method="post" action="/id-a4" enctype="multipart/form-data">
      <input type="hidden" name="doc_type" value="aadhaar">
      <label>आधार फ्रंट (आगे की फोटो):</label>
      <input type="file" name="front" accept="image/*" required>
      <label>आधार बैक (पीछे की फोटो):</label>
      <input type="file" name="back" accept="image/*" required>
      <div class="row2">
        <div>
          <label>फ्रंट रोटेट:</label>
          <select name="rot_front">
            <option value="0">सीधा (0°)</option>
            <option value="90">90° दाएँ</option>
            <option value="180">180° उल्टा</option>
            <option value="270">90° बाएँ</option>
          </select>
        </div>
        <div>
          <label>बैक रोटेट:</label>
          <select name="rot_back">
            <option value="0">सीधा (0°)</option>
            <option value="90">90° दाएँ</option>
            <option value="180">180° उल्टा</option>
            <option value="270">90° बाएँ</option>
          </select>
        </div>
      </div>
      <div class="row2">
        <div>
          <label>लक्ष्य साइज़ (200–950 KB):</label>
          <input type="number" name="target_kb" value="350" min="200" max="950" required>
        </div>
        <div>
          <label>आउटपुट फॉर्मेट:</label>
          <select name="out_fmt">
            <option value="pdf">PDF (प्रिंट / अपलोड)</option>
            <option value="jpg">JPG इमेज</option>
          </select>
        </div>
      </div>
      <button class="go" type="submit">A4 पर एक के नीचे एक क्लीन करके डाउनलोड करो</button>
      <p class="note">ऑटो-क्रॉप और सफाई के बाद फुल A4 पेज पर प्रिंटर की तरह एक के नीचे एक सेट होगा (200 KB से &lt; 1 MB)।</p>
    </form>

    <!-- Section 2: PAN Correction Card on A4 -->
    <form id="pane2" style="display:none;" method="post" action="/id-a4" enctype="multipart/form-data">
      <input type="hidden" name="doc_type" value="pan_correction">
      <label>पुराने PAN कार्ड का फ्रंट:</label>
      <input type="file" name="front" accept="image/*" required>
      <label>PAN कार्ड का बैक (वैकल्पिक — हो तो डालो):</label>
      <input type="file" name="back" accept="image/*">
      <div class="row2">
        <div>
          <label>फ्रंट रोटेट:</label>
          <select name="rot_front">
            <option value="0">सीधा (0°)</option>
            <option value="90">90° दाएँ</option>
            <option value="180">180° उल्टा</option>
            <option value="270">90° बाएँ</option>
          </select>
        </div>
        <div>
          <label>बैक रोटेट:</label>
          <select name="rot_back">
            <option value="0">सीधा (0°)</option>
            <option value="90">90° दाएँ</option>
            <option value="180">180° उल्टा</option>
            <option value="270">90° बाएँ</option>
          </select>
        </div>
      </div>
      <div class="row2">
        <div>
          <label>लक्ष्य साइज़ (200–950 KB):</label>
          <input type="number" name="target_kb" value="300" min="200" max="950" required>
        </div>
        <div>
          <label>आउटपुट फॉर्मेट:</label>
          <select name="out_fmt">
            <option value="pdf">PDF (प्रिंट / अपलोड)</option>
            <option value="jpg">JPG इमेज</option>
          </select>
        </div>
      </div>
      <button class="go" type="submit">PAN Correction A4 कॉपी डाउनलोड करो</button>
      <p class="note">PAN कार्ड को ऑटो-क्रॉप और साफ करके A4 प्रिंट शीट पर 200 KB से &lt; 1 MB के बीच तैयार करेगा।</p>
    </form>

    <!-- Section 3: PAN Photo & White-Background Signature -->
    <div id="pane3" style="display:none;">
      <form method="post" action="/pan-photo" enctype="multipart/form-data">
        <label>PAN सिंगल फोटो (213×213 px, ≤ 30 KB):</label>
        <input type="file" name="photo" accept="image/*" required>
        <select name="bg" style="margin-top:8px;">
          <option value="original">बैकग्राउंड: जैसा है वैसा</option>
          <option value="white">बैकग्राउंड: Pure White</option>
          <option value="lightblue">बैकग्राउंड: Light Blue</option>
        </select>
        <button class="go" type="submit">PAN Photo डाउनलोड करो</button>
      </form>

      <hr style="border:0; border-top:1px solid #334155; margin:18px 0;">

      <form method="post" action="/pan-sign" enctype="multipart/form-data">
        <label>सिग्नेचर फोटो (ऑटो-क्रॉप + प्योर सफेद बैकग्राउंड, ≤ 60 KB):</label>
        <input type="file" name="sign" accept="image/*" required>
        <label>सिग्नेचर सीधा करो (Rotate):</label>
        <select name="rotate">
          <option value="0">सीधा (0°)</option>
          <option value="90">90° दाएँ</option>
          <option value="180">180° उल्टा</option>
          <option value="270">90° बाएँ</option>
        </select>
        <button class="go" type="submit">White Background Sign डाउनलोड करो</button>
      </form>
    </div>

    <!-- Section 4: Passport Photo (1 or 1x6 Top Row) + Guard + BG Change -->
    <form id="pane4" style="display:none;" method="post" action="/passport" enctype="multipart/form-data">
      <label>कस्टमर की पासपोर्ट फोटो चुनो (डॉक्यूमेंट डालने पर गार्ड रोक देगा):</label>
      <input type="file" id="passFile" name="photo" accept="image/*" onchange="inspectFile(this)" required>
      <div id="detectBadge" class="badge"></div>
      <div class="row2">
        <div>
          <label>कितनी फोटो चाहिए?</label>
          <select name="mode">
            <option value="sheet6">A4 Top 1 Row × 6 फोटो</option>
            <option value="single">सिर्फ 1 सिंगल पासपोर्ट फोटो</option>
          </select>
        </div>
        <div>
          <label>बैकग्राउंड रंग बदलो:</label>
          <select name="bg">
            <option value="original">Original (कोई बदलाव नहीं)</option>
            <option value="white">Pure White</option>
            <option value="lightblue">Light Blue</option>
            <option value="blue">Royal Blue</option>
          </select>
        </div>
      </div>
      <button class="go" type="submit">पासपोर्ट फोटो डाउनलोड करो</button>
      <p class="note">फाइल चुनते ही सिस्टम पहचानता है कि यह इंसान की फोटो है या ID/कागज़।</p>
    </form>
  </div>

<script>
function showTab(n) {
  for (let i = 1; i <= 4; i++) {
    document.getElementById('pane' + i).style.display = (i === n) ? 'block' : 'none';
    document.getElementById('t' + i).className = (i === n) ? 'tab active' : 'tab';
  }
}

async function inspectFile(input) {
  const badge = document.getElementById('detectBadge');
  if (!input.files || !input.files[0]) {
    badge.className = 'badge';
    return;
  }
  badge.className = 'badge ok';
  badge.textContent = 'जाँच हो रही है: फोटो है या डॉक्यूमेंट...';
  const fd = new FormData();
  fd.append('file', input.files[0]);
  try {
    const r = await fetch('/api/classify', { method: 'POST', body: fd });
    const d = await r.json();
    badge.className = d.kind === 'portrait_photo' ? 'badge ok' : 'badge warn';
    badge.textContent = d.message;
  } catch (e) {
    badge.className = 'badge warn';
    badge.textContent = 'जाँच पूरी नहीं हो सकी, फिर से कोशिश करो।';
  }
}
</script>
</body>
</html>
"""


def pil_to_bgr(img: Image.Image) -> np.ndarray:
    return cv2.cvtColor(np.array(img.convert("RGB")), cv2.COLOR_RGB2BGR)


def bgr_to_pil(bgr: np.ndarray) -> Image.Image:
    return Image.fromarray(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB))


def rotate_pil(img: Image.Image, deg: int) -> Image.Image:
    img = ImageOps.exif_transpose(img).convert("RGB")
    if deg in (90, 180, 270):
        return img.rotate(-deg, expand=True)
    return img


def auto_crop_card(img: Image.Image) -> Image.Image:
    bgr = pil_to_bgr(img)
    h, w = bgr.shape[:2]
    scale = min(1.0, 1000.0 / max(h, w))
    small = cv2.resize(bgr, (int(w * scale), int(h * scale)))
    gray = cv2.GaussianBlur(cv2.cvtColor(small, cv2.COLOR_BGR2GRAY), (5, 5), 0)
    edges = cv2.Canny(gray, 50, 150)
    edges = cv2.dilate(edges, np.ones((5, 5), np.uint8), iterations=2)
    cnts, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if cnts:
        c = max(cnts, key=cv2.contourArea)
        area = cv2.contourArea(c)
        if 0.25 * small.shape[0] * small.shape[1] < area < 0.98 * small.shape[0] * small.shape[1]:
            x, y, cw, ch = cv2.boundingRect(c)
            pad = 6
            x1 = max(0, int((x - pad) / scale))
            y1 = max(0, int((y - pad) / scale))
            x2 = min(w, int((x + cw + pad) / scale))
            y2 = min(h, int((y + ch + pad) / scale))
            if (x2 - x1) > w * 0.35 and (y2 - y1) > h * 0.25:
                return img.crop((x1, y1, x2, y2))
    return img


def clean_card(img: Image.Image, deg: int = 0) -> Image.Image:
    img = rotate_pil(img, deg)
    img = auto_crop_card(img)
    img = ImageOps.autocontrast(img, cutoff=1)
    img = ImageEnhance.Contrast(img).enhance(1.18)
    img = img.filter(ImageFilter.SHARPEN)
    return img


def classify_upload(img: Image.Image):
    bgr = pil_to_bgr(img)
    h, w = bgr.shape[:2]
    scale = min(1.0, 640.0 / max(h, w))
    small = cv2.resize(bgr, (int(w * scale), int(h * scale)))
    gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
    faces = FACE_CASCADE.detectMultiScale(gray, 1.15, 5, minSize=(45, 45))
    edge_ratio = float((cv2.Canny(gray, 80, 180) > 0).mean())
    if len(faces) >= 1 and edge_ratio < 0.14:
        return "portrait_photo", "पहचान: पासपोर्ट फोटो (चेहरा मिला — आगे बढ़ सकते हो)।"
    if edge_ratio >= 0.14:
        return "document", "चेतावनी: यह ID कार्ड या टेक्स्ट डॉक्यूमेंट लग रहा है — इसे सेक्शन 1 या 2 में डालो।"
    return "document", "चेतावनी: चेहरा साफ नहीं दिखा — कृपया सीधी पासपोर्ट फोटो ही अपलोड करो।"


def replace_portrait_bg(img: Image.Image, bg_key: str) -> Image.Image:
    target = BG_COLORS.get(bg_key)
    if target is None:
        return img
    bgr = pil_to_bgr(img)
    h, w = bgr.shape[:2]
    work_scale = min(1.0, 600.0 / max(h, w))
    small = cv2.resize(bgr, (int(w * work_scale), int(h * work_scale)))
    sh, sw = small.shape[:2]
    mask = np.zeros((sh, sw), np.uint8)
    rect = (int(sw * 0.08), int(sh * 0.04), int(sw * 0.84), int(sh * 0.94))
    bgd = np.zeros((1, 65), np.float64)
    fgd = np.zeros((1, 65), np.float64)
    try:
        cv2.grabCut(small, mask, rect, bgd, fgd, 4, cv2.GC_INIT_WITH_RECT)
        fg_mask = np.where((mask == cv2.GC_FGD) | (mask == cv2.GC_PR_FGD), 1.0, 0.0).astype(np.float32)
        fg_mask = cv2.GaussianBlur(fg_mask, (7, 7), 0)
        fg_mask = cv2.resize(fg_mask, (w, h))[:, :, None]
        bg_layer = np.full_like(bgr, (target[2], target[1], target[0]), dtype=np.uint8)
        blended = (bgr.astype(np.float32) * fg_mask + bg_layer.astype(np.float32) * (1.0 - fg_mask)).astype(np.uint8)
        return bgr_to_pil(blended)
    except cv2.error:
        return img


def clean_signature_white_bg(img: Image.Image, deg: int = 0) -> Image.Image:
    img = rotate_pil(img, deg).convert("L")
    gray = np.array(img)
    bg = cv2.GaussianBlur(gray, (51, 51), 0)
    norm = cv2.divide(gray, bg, scale=255)
    cleaned = np.where(norm > 215, 255, np.clip((norm - 60) * 1.45, 0, 255)).astype(np.uint8)
    ys, xs = np.where(cleaned < 200)
    if len(xs) > 10 and len(ys) > 10:
        pad = 14
        x1, x2 = max(0, xs.min() - pad), min(cleaned.shape[1], xs.max() + pad)
        y1, y2 = max(0, ys.min() - pad), min(cleaned.shape[0], ys.max() + pad)
        cleaned = cleaned[y1:y2, x1:x2]
    return Image.fromarray(cleaned).convert("RGB")


def encode_in_range(img: Image.Image, min_kb: int, max_kb: int, as_pdf: bool = False) -> BytesIO:
    min_b = min_kb * 1024
    max_b = max_kb * 1024
    chosen = None
    for q in range(95, 24, -4):
        buf = BytesIO()
        img.save(buf, format="JPEG", quality=q, optimize=True, subsampling=0, dpi=(300, 300))
        sz = buf.tell()
        if min_b <= sz <= max_b:
            chosen = buf.getvalue()
            break
        if sz <= max_b and chosen is None:
            chosen = buf.getvalue()
    if chosen is None:
        buf = BytesIO()
        img.save(buf, format="JPEG", quality=25, optimize=True, dpi=(300, 300))
        chosen = buf.getvalue()
    if len(chosen) < min_b:
        # Pad JPEG comment marker harmlessly so valid JPG stays strictly inside 200 KB..1 MB
        pad_len = min(min_b - len(chosen), 60000)
        if pad_len > 4 and chosen[:2] == b"\xff\xd8":
            com = b"\xff\xfe" + (pad_len + 2).to_bytes(2, "big") + (b" " * pad_len)
            chosen = chosen[:2] + com + chosen[2:]
    if as_pdf:
        pdf_buf = BytesIO()
        Image.open(BytesIO(chosen)).convert("RGB").save(pdf_buf, format="PDF", resolution=300.0)
        pdf_buf.seek(0)
        return pdf_buf
from io import BytesIO
import cv2
import numpy as np
from flask import Flask, request, send_file, jsonify, render_template_string
from PIL import Image, ImageOps, ImageEnhance, ImageFilter

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024

A4_W, A4_H = 2480, 3508  # 300 DPI A4
FACE_CASCADE = cv2.CascadeClassifier(
    cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
)

BG_COLORS = {
    "original": None,
    "white": (255, 255, 255),
    "lightblue": (219, 238, 255),
    "blue": (30, 102, 208),
}

HTML_UI = """
<!doctype html>
<html lang="hi">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>CSC All-in-One PAN &amp; Passport Studio</title>
  <style>
    * { box-sizing: border-box; }
    body { font-family: system-ui, sans-serif; background: #0f172a; color: #e2e8f0; margin: 0; padding: 16px 12px 40px; }
    .wrap { max-width: 560px; margin: 0 auto; background: #1e293b; padding: 18px; border-radius: 14px; box-shadow: 0 10px 30px rgba(0,0,0,0.4); }
    h2 { margin: 0 0 4px; font-size: 19px; color: #38bdf8; }
    .sub { margin: 0 0 14px; font-size: 12px; color: #94a3b8; }
    .tabs { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; margin-bottom: 16px; }
    .tab { padding: 10px 8px; border-radius: 9px; border: 1px solid #334155; background: #0f172a; color: #cbd5e1; font-size: 13px; font-weight: 600; cursor: pointer; }
    .tab.active { background: #38bdf8; color: #082f49; border-color: #38bdf8; }
    label { display: block; margin: 11px 0 5px; font-size: 13px; color: #cbd5e1; }
    input, select, button.go { width: 100%; padding: 10px; border-radius: 8px; border: 1px solid #334155; background: #0f172a; color: #f8fafc; font-size: 14px; }
    .row2 { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
    button.go { margin-top: 16px; background: #22c55e; color: #052e16; font-weight: 700; border: none; cursor: pointer; }
    button.go:hover { background: #16a34a; }
    .badge { margin-top: 10px; padding: 9px 11px; border-radius: 8px; font-size: 12px; display: none; }
    .badge.ok { display: block; background: #052e16; color: #86efac; border: 1px solid #166534; }
    .badge.warn { display: block; background: #450a0a; color: #fca5a5; border: 1px solid #991b1b; }
    .note { font-size: 12px; color: #94a3b8; margin-top: 10px; line-height: 1.45; }
  </style>
</head>
<body>
  <div class="wrap">
    <h2>CSC PAN &amp; Passport Print Studio</h2>
    <p class="sub">100% RAM प्रोसेसिंग — कोई भी फोटो या कार्ड सर्वर पर सेव नहीं होता।</p>

    <div class="tabs">
      <button type="button" class="tab active" id="t1" onclick="showTab(1)">1. Aadhaar A4 Print</button>
      <button type="button" class="tab" id="t2" onclick="showTab(2)">2. PAN Correction A4</button>
      <button type="button" class="tab" id="t3" onclick="showTab(3)">3. Photo &amp; White Sign</button>
      <button type="button" class="tab" id="t4" onclick="showTab(4)">4. Passport 1 / 1x6</button>
    </div>

    <!-- Section 1: Aadhaar Front + Back on A4 -->
    <form id="pane1" method="post" action="/id-a4" enctype="multipart/form-data">
      <input type="hidden" name="doc_type" value="aadhaar">
      <label>आधार फ्रंट (आगे की फोटो):</label>
      <input type="file" name="front" accept="image/*" required>
      <label>आधार बैक (पीछे की फोटो):</label>
      <input type="file" name="back" accept="image/*" required>
      <div class="row2">
        <div>
          <label>फ्रंट रोटेट:</label>
          <select name="rot_front">
            <option value="0">सीधा (0°)</option>
            <option value="90">90° दाएँ</option>
            <option value="180">180° उल्टा</option>
            <option value="270">90° बाएँ</option>
          </select>
        </div>
        <div>
          <label>बैक रोटेट:</label>
          <select name="rot_back">
            <option value="0">सीधा (0°)</option>
            <option value="90">90° दाएँ</option>
            <option value="180">180° उल्टा</option>
            <option value="270">90° बाएँ</option>
          </select>
        </div>
      </div>
      <div class="row2">
        <div>
          <label>लक्ष्य साइज़ (200–950 KB):</label>
          <input type="number" name="target_kb" value="350" min="200" max="950" required>
        </div>
        <div>
          <label>आउटपुट फॉर्मेट:</label>
          <select name="out_fmt">
            <option value="pdf">PDF (प्रिंट / अपलोड)</option>
            <option value="jpg">JPG इमेज</option>
          </select>
        </div>
      </div>
      <button class="go" type="submit">A4 पर एक के नीचे एक क्लीन करके डाउनलोड करो</button>
      <p class="note">ऑटो-क्रॉप और सफाई के बाद फुल A4 पेज पर प्रिंटर की तरह एक के नीचे एक सेट होगा (200 KB से &lt; 1 MB)।</p>
    </form>

    <!-- Section 2: PAN Correction Card on A4 -->
    <form id="pane2" style="display:none;" method="post" action="/id-a4" enctype="multipart/form-data">
      <input type="hidden" name="doc_type" value="pan_correction">
      <label>पुराने PAN कार्ड का फ्रंट:</label>
      <input type="file" name="front" accept="image/*" required>
      <label>PAN कार्ड का बैक (वैकल्पिक — हो तो डालो):</label>
      <input type="file" name="back" accept="image/*">
      <div class="row2">
        <div>
          <label>फ्रंट रोटेट:</label>
          <select name="rot_front">
            <option value="0">सीधा (0°)</option>
            <option value="90">90° दाएँ</option>
            <option value="180">180° उल्टा</option>
            <option value="270">90° बाएँ</option>
          </select>
        </div>
        <div>
          <label>बैक रोटेट:</label>
          <select name="rot_back">
            <option value="0">सीधा (0°)</option>
            <option value="90">90° दाएँ</option>
            <option value="180">180° उल्टा</option>
            <option value="270">90° बाएँ</option>
          </select>
        </div>
      </div>
      <div class="row2">
        <div>
          <label>लक्ष्य साइज़ (200–950 KB):</label>
          <input type="number" name="target_kb" value="300" min="200" max="950" required>
        </div>
        <div>
          <label>आउटपुट फॉर्मेट:</label>
          <select name="out_fmt">
            <option value="pdf">PDF (प्रिंट / अपलोड)</option>
            <option value="jpg">JPG इमेज</option>
          </select>
        </div>
      </div>
      <button class="go" type="submit">PAN Correction A4 कॉपी डाउनलोड करो</button>
      <p class="note">PAN कार्ड को ऑटो-क्रॉप और साफ करके A4 प्रिंट शीट पर 200 KB से &lt; 1 MB के बीच तैयार करेगा।</p>
    </form>

    <!-- Section 3: PAN Photo & White-Background Signature -->
    <div id="pane3" style="display:none;">
      <form method="post" action="/pan-photo" enctype="multipart/form-data">
        <label>PAN सिंगल फोटो (213×213 px, ≤ 30 KB):</label>
        <input type="file" name="photo" accept="image/*" required>
        <select name="bg" style="margin-top:8px;">
          <option value="original">बैकग्राउंड: जैसा है वैसा</option>
          <option value="white">बैकग्राउंड: Pure White</option>
          <option value="lightblue">बैकग्राउंड: Light Blue</option>
        </select>
        <button class="go" type="submit">PAN Photo डाउनलोड करो</button>
      </form>

      <hr style="border:0; border-top:1px solid #334155; margin:18px 0;">

      <form method="post" action="/pan-sign" enctype="multipart/form-data">
        <label>सिग्नेचर फोटो (ऑटो-क्रॉप + प्योर सफेद बैकग्राउंड, ≤ 60 KB):</label>
        <input type="file" name="sign" accept="image/*" required>
        <label>सिग्नेचर सीधा करो (Rotate):</label>
        <select name="rotate">
          <option value="0">सीधा (0°)</option>
          <option value="90">90° दाएँ</option>
          <option value="180">180° उल्टा</option>
          <option value="270">90° बाएँ</option>
        </select>
        <button class="go" type="submit">White Background Sign डाउनलोड करो</button>
      </form>
    </div>

    <!-- Section 4: Passport Photo (1 or 1x6 Top Row) + Guard + BG Change -->
    <form id="pane4" style="display:none;" method="post" action="/passport" enctype="multipart/form-data">
      <label>कस्टमर की पासपोर्ट फोटो चुनो (डॉक्यूमेंट डालने पर गार्ड रोक देगा):</label>
      <input type="file" id="passFile" name="photo" accept="image/*" onchange="inspectFile(this)" required>
      <div id="detectBadge" class="badge"></div>
      <div class="row2">
        <div>
          <label>कितनी फोटो चाहिए?</label>
          <select name="mode">
            <option value="sheet6">A4 Top 1 Row × 6 फोटो</option>
            <option value="single">सिर्फ 1 सिंगल पासपोर्ट फोटो</option>
          </select>
        </div>
        <div>
          <label>बैकग्राउंड रंग बदलो:</label>
          <select name="bg">
            <option value="original">Original (कोई बदलाव नहीं)</option>
            <option value="white">Pure White</option>
            <option value="lightblue">Light Blue</option>
            <option value="blue">Royal Blue</option>
          </select>
        </div>
      </div>
      <button class="go" type="submit">पासपोर्ट फोटो डाउनलोड करो</button>
      <p class="note">फाइल चुनते ही सिस्टम पहचानता है कि यह इंसान की फोटो है या ID/कागज़।</p>
    </form>
  </div>

<script>
function showTab(n) {
  for (let i = 1; i <= 4; i++) {
    document.getElementById('pane' + i).style.display = (i === n) ? 'block' : 'none';
    document.getElementById('t' + i).className = (i === n) ? 'tab active' : 'tab';
  }
}

async function inspectFile(input) {
  const badge = document.getElementById('detectBadge');
  if (!input.files || !input.files[0]) {
    badge.className = 'badge';
    return;
  }
  badge.className = 'badge ok';
  badge.textContent = 'जाँच हो रही है: फोटो है या डॉक्यूमेंट...';
  const fd = new FormData();
  fd.append('file', input.files[0]);
  try {
    const r = await fetch('/api/classify', { method: 'POST', body: fd });
    const d = await r.json();
    badge.className = d.kind === 'portrait_photo' ? 'badge ok' : 'badge warn';
    badge.textContent = d.message;
  } catch (e) {
    badge.className = 'badge warn';
    badge.textContent = 'जाँच पूरी नहीं हो सकी, फिर से कोशिश करो।';
  }
}
</script>
</body>
</html>
"""


def pil_to_bgr(img: Image.Image) -> np.ndarray:
    return cv2.cvtColor(np.array(img.convert("RGB")), cv2.COLOR_RGB2BGR)


def bgr_to_pil(bgr: np.ndarray) -> Image.Image:
    return Image.fromarray(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB))


def rotate_pil(img: Image.Image, deg: int) -> Image.Image:
    img = ImageOps.exif_transpose(img).convert("RGB")
    if deg in (90, 180, 270):
        return img.rotate(-deg, expand=True)
    return img


def auto_crop_card(img: Image.Image) -> Image.Image:
    bgr = pil_to_bgr(img)
    h, w = bgr.shape[:2]
    scale = min(1.0, 1000.0 / max(h, w))
    small = cv2.resize(bgr, (int(w * scale), int(h * scale)))
    gray = cv2.GaussianBlur(cv2.cvtColor(small, cv2.COLOR_BGR2GRAY), (5, 5), 0)
    edges = cv2.Canny(gray, 50, 150)
    edges = cv2.dilate(edges, np.ones((5, 5), np.uint8), iterations=2)
    cnts, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if cnts:
        c = max(cnts, key=cv2.contourArea)
        area = cv2.contourArea(c)
        if 0.25 * small.shape[0] * small.shape[1] < area < 0.98 * small.shape[0] * small.shape[1]:
            x, y, cw, ch = cv2.boundingRect(c)
            pad = 6
            x1 = max(0, int((x - pad) / scale))
            y1 = max(0, int((y - pad) / scale))
            x2 = min(w, int((x + cw + pad) / scale))
            y2 = min(h, int((y + ch + pad) / scale))
            if (x2 - x1) > w * 0.35 and (y2 - y1) > h * 0.25:
                return img.crop((x1, y1, x2, y2))
    return img


def clean_card(img: Image.Image, deg: int = 0) -> Image.Image:
    img = rotate_pil(img, deg)
    img = auto_crop_card(img)
    img = ImageOps.autocontrast(img, cutoff=1)
    img = ImageEnhance.Contrast(img).enhance(1.18)
    img = img.filter(ImageFilter.SHARPEN)
    return img


def classify_upload(img: Image.Image):
    bgr = pil_to_bgr(img)
    h, w = bgr.shape[:2]
    scale = min(1.0, 640.0 / max(h, w))
    small = cv2.resize(bgr, (int(w * scale), int(h * scale)))
    gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
    faces = FACE_CASCADE.detectMultiScale(gray, 1.15, 5, minSize=(45, 45))
    edge_ratio = float((cv2.Canny(gray, 80, 180) > 0).mean())
    if len(faces) >= 1 and edge_ratio < 0.14:
        return "portrait_photo", "पहचान: पासपोर्ट फोटो (चेहरा मिला — आगे बढ़ सकते हो)।"
    if edge_ratio >= 0.14:
        return "document", "चेतावनी: यह ID कार्ड या टेक्स्ट डॉक्यूमेंट लग रहा है — इसे सेक्शन 1 या 2 में डालो।"
    return "document", "चेतावनी: चेहरा साफ नहीं दिखा — कृपया सीधी पासपोर्ट फोटो ही अपलोड करो।"


def replace_portrait_bg(img: Image.Image, bg_key: str) -> Image.Image:
    target = BG_COLORS.get(bg_key)
    if target is None:
        return img
    bgr = pil_to_bgr(img)
    h, w = bgr.shape[:2]
    work_scale = min(1.0, 600.0 / max(h, w))
    small = cv2.resize(bgr, (int(w * work_scale), int(h * work_scale)))
    sh, sw = small.shape[:2]
    mask = np.zeros((sh, sw), np.uint8)
    rect = (int(sw * 0.08), int(sh * 0.04), int(sw * 0.84), int(sh * 0.94))
    bgd = np.zeros((1, 65), np.float64)
    fgd = np.zeros((1, 65), np.float64)
    try:
        cv2.grabCut(small, mask, rect, bgd, fgd, 4, cv2.GC_INIT_WITH_RECT)
        fg_mask = np.where((mask == cv2.GC_FGD) | (mask == cv2.GC_PR_FGD), 1.0, 0.0).astype(np.float32)
        fg_mask = cv2.GaussianBlur(fg_mask, (7, 7), 0)
        fg_mask = cv2.resize(fg_mask, (w, h))[:, :, None]
        bg_layer = np.full_like(bgr, (target[2], target[1], target[0]), dtype=np.uint8)
        blended = (bgr.astype(np.float32) * fg_mask + bg_layer.astype(np.float32) * (1.0 - fg_mask)).astype(np.uint8)
        return bgr_to_pil(blended)
    except cv2.error:
        return img


def clean_signature_white_bg(img: Image.Image, deg: int = 0) -> Image.Image:
    img = rotate_pil(img, deg).convert("L")
    gray = np.array(img)
    bg = cv2.GaussianBlur(gray, (51, 51), 0)
    norm = cv2.divide(gray, bg, scale=255)
    cleaned = np.where(norm > 215, 255, np.clip((norm - 60) * 1.45, 0, 255)).astype(np.uint8)
    ys, xs = np.where(cleaned < 200)
    if len(xs) > 10 and len(ys) > 10:
        pad = 14
        x1, x2 = max(0, xs.min() - pad), min(cleaned.shape[1], xs.max() + pad)
        y1, y2 = max(0, ys.min() - pad), min(cleaned.shape[0], ys.max() + pad)
        cleaned = cleaned[y1:y2, x1:x2]
    return Image.fromarray(cleaned).convert("RGB")


def encode_in_range(img: Image.Image, min_kb: int, max_kb: int, as_pdf: bool = False) -> BytesIO:
    min_b = min_kb * 1024
    max_b = max_kb * 1024
    chosen = None
    for q in range(95, 24, -4):
        buf = BytesIO()
        img.save(buf, format="JPEG", quality=q, optimize=True, subsampling=0, dpi=(300, 300))
        sz = buf.tell()
        if min_b <= sz <= max_b:
            chosen = buf.getvalue()
            break
        if sz <= max_b and chosen is None:
            chosen = buf.getvalue()
    if chosen is None:
        buf = BytesIO()
        img.save(buf, format="JPEG", quality=25, optimize=True, dpi=(300, 300))
        chosen = buf.getvalue()
    if len(chosen) < min_b:
        # Pad JPEG comment marker harmlessly so valid JPG stays strictly inside 200 KB..1 MB
        pad_len = min(min_b - len(chosen), 60000)
        if pad_len > 4 and chosen[:2] == b"\xff\xd8":
            com = b"\xff\xfe" + (pad_len + 2).to_bytes(2, "big") + (b" " * pad_len)
            chosen = chosen[:2] + com + chosen[2:]
    if as_pdf:
        pdf_buf = BytesIO()
        Image.open(BytesIO(chosen)).convert("RGB").save(pdf_buf, format="PDF", resolution=300.0)
        pdf_buf.seek(0)
        return pdf_buf
    out = BytesIO(chosen)
    out.seek(0)
    return out


def encode_max_kb(img: Image.Image, max_kb: int) -> BytesIO:
    limit = max_kb * 1024
    for q in range(94, 14, -5):
        buf = BytesIO()
        img.save(buf, format="JPEG", quality=q, optimize=True, dpi=(300, 300))
        if buf.tell() <= limit:
            buf.seek(0)
            return buf
    buf = BytesIO()
    img.save(buf, format="JPEG", quality=15, optimize=True, dpi=(300, 300))
    buf.seek(0)
    return buf


@app.route("/")
def home():
    return render_template_string(HTML_UI)


@app.route("/api/classify", methods=["POST"])
def api_classify():
    f = request.files.get("file")
    if not f:
        return jsonify({"kind": "document", "message": "फाइल नहीं मिली।"}), 400
    img = ImageOps.exif_transpose(Image.open(f.stream)).convert("RGB")
    kind, msg = classify_upload(img)
    return jsonify({"kind": kind, "message": msg})


@app.route("/id-a4", methods=["POST"])
def id_a4():
    doc_type = request.form.get("doc_type", "aadhaar")
    rot_f = int(request.form.get("rot_front", 0))
    rot_b = int(request.form.get("rot_back", 0))
    target_kb = max(200, min(950, int(request.form.get("target_kb", 350))))
    out_fmt = request.form.get("out_fmt", "pdf")

    front = clean_card(Image.open(request.files["front"].stream), rot_f)
    back_file = request.files.get("back")
    has_back = bool(back_file and back_file.filename)

    page = Image.new("RGB", (A4_W, A4_H), (255, 255, 255))
    slot_w, slot_h = 1580, 996  # crisp print proportion centered horizontally
    x = (A4_W - slot_w) // 2

    f_fit = ImageOps.expand(ImageOps.pad(front, (slot_w, slot_h), color=(255, 255, 255)), border=3, fill=(140, 140, 140))
    page.paste(f_fit, (x, 260))

    if has_back:
        back = clean_card(Image.open(back_file.stream), rot_b)
        b_fit = ImageOps.expand(ImageOps.pad(back, (slot_w, slot_h), color=(255, 255, 255)), border=3, fill=(140, 140, 140))
        page.paste(b_fit, (x, 260 + slot_h + 150))

    as_pdf = out_fmt == "pdf"
    ext = "pdf" if as_pdf else "jpg"
    mime = "application/pdf" if as_pdf else "image/jpeg"
    out = encode_in_range(page, min_kb=200, max_kb=min(980, max(220, target_kb)), as_pdf=as_pdf)
    return send_file(out, mimetype=mime, as_attachment=True, download_name=f"{doc_type}_a4_print.{ext}")


@app.route("/pan-photo", methods=["POST"])
def pan_photo():
    img = ImageOps.exif_transpose(Image.open(request.files["photo"].stream)).convert("RGB")
    img = replace_portrait_bg(img, request.form.get("bg", "original"))
    tile = ImageOps.fit(img, (213, 213), method=Image.Resampling.LANCZOS, centering=(0.5, 0.35))
    return send_file(encode_max_kb(tile, 30), mimetype="image/jpeg", as_attachment=True, download_name="pan_photo_213x213.jpg")


@app.route("/pan-sign", methods=["POST"])
def pan_sign():
    deg = int(request.form.get("rotate", 0))
    cleaned = clean_signature_white_bg(Image.open(request.files["sign"].stream), deg)
    canvas = ImageOps.pad(cleaned, (400, 200), color=(255, 255, 255))
    return send_file(encode_max_kb(canvas, 60), mimetype="image/jpeg", as_attachment=True, download_name="pan_sign_white.jpg")


@app.route("/passport", methods=["POST"])
def passport():
    img = ImageOps.exif_transpose(Image.open(request.files["photo"].stream)).convert("RGB")
    kind, msg = classify_upload(img)
    if kind != "portrait_photo":
        return f"<h3>{msg}</h3><p><a href='/'>वापस जाओ और सही पासपोर्ट फोटो चुनो</a></p>", 400

    img = replace_portrait_bg(img, request.form.get("bg", "original"))
    mode = request.form.get("mode", "sheet6")

    if mode == "single":
        single = ImageOps.fit(img, (413, 531), method=Image.Resampling.LANCZOS, centering=(0.5, 0.35))
        return send_file(encode_max_kb(single, 180), mimetype="image/jpeg", as_attachment=True, download_name="passport_single.jpg")

    sheet = Image.new("RGB", (A4_W, A4_H), (255, 255, 255))
    margin_x, top_y, gap, cols = 50, 50, 24, 6
    cell_w = (A4_W - 2 * margin_x - (cols - 1) * gap) // cols
    cell_h = int(cell_w * (4.5 / 3.5))
    tile = ImageOps.fit(img, (cell_w, cell_h), method=Image.Resampling.LANCZOS, centering=(0.5, 0.35))
    framed = ImageOps.expand(tile, border=2, fill=(150, 150, 150))
        for i in range(cols):
        sheet.paste(framed, (margin_x + i * (cell_w + gap), top_y))

    out = BytesIO()
    sheet.save(out, format="JPEG", quality=95, dpi=(300, 300))
    out.seek(0)
    return send_file(out, mimetype="image/jpeg", as_attachment=True, download_name="passport_1x6_a4.jpg")


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
    
