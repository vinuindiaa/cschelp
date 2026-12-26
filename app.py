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

<script>
function showTab(n) {
  document.getElementById('pane1').style.display = n === 1 ? 'block' : 'none';
  document.getElementById('pane2').style.display = n === 2 ? 'block' : 'none';
  document.getElementById('t1').className = n === 1 ? 'tab active' : 'tab';
  document.getElementById('t2').className = n === 2 ? 'tab active' : 'tab';
}
</script>
</body>
</html>
"""

def clean_doc(img: Image.Image) -> Image.Image:
    img = ImageOps.exif_transpose(img).convert("RGB")
    img = ImageOps.autocontrast(img, cutoff=1)
    img = ImageEnhance.Contrast(img).enhance(1.2)
    img = img.filter(ImageFilter.SHARPEN)
    return img

def save_under_kb(img: Image.Image, max_kb: int) -> BytesIO:
    limit = max(20, max_kb) * 1024
    work = img.copy()
    for _ in range(5):
        for q in range(92, 19, -6):
            buf = BytesIO()
            work.save(buf, format="JPEG", quality=q, optimize=True, dpi=(300, 300))
            if buf.tell() <= limit:
                buf.seek(0)
                return buf
        w, h = work.size
        work = work.resize((int(w * 0.85), int(h * 0.85)), Image.Resampling.LANCZOS)
    buf = BytesIO()
    work.save(buf, format="JPEG", quality=20, optimize=True)
    buf.seek(0)
    return buf

@app.route("/")
def home():
    return render_template_string(HTML_UI)

@app.route("/passport-sheet", methods=["POST"])
def passport_sheet():
    f = request.files.get("photo")
    src = ImageOps.exif_transpose(Image.open(f.stream)).convert("RGB")

    # A4 at 300 DPI: 2480 x 3508 px
    sheet = Image.new("RGB", (2480, 3508), (255, 255, 255))
    margin_x = 50
    top_y = 50
    gap = 24
    cols = 6
    cell_w = (2480 - 2 * margin_x - (cols - 1) * gap) // cols
    cell_h = int(cell_w * (4.5 / 3.5))

    tile = ImageOps.fit(src, (cell_w, cell_h), method=Image.Resampling.LANCZOS, centering=(0.5, 0.35))
    framed = ImageOps.expand(tile, border=2, fill=(160, 160, 160))

    for i in range(cols):
        x = margin_x + i * (cell_w + gap)
        sheet.paste(framed, (x, top_y))

    out = BytesIO()
    sheet.save(out, format="JPEG", quality=95, dpi=(300, 300))
    out.seek(0)
    return send_file(out, mimetype="image/jpeg", as_attachment=True, download_name="passport_1x6_a4.jpg")

@app.route("/aadhaar-merge", methods=["POST"])
def aadhaar_merge():
    front = clean_doc(Image.open(request.files["front"].stream))
    back = clean_doc(Image.open(request.files["back"].stream))
    target_kb = int(request.form.get("target_kb", 200))

    card_w, card_h = 1012, 638
    front = ImageOps.pad(front, (card_w, card_h), color=(255, 255, 255))
    back = ImageOps.pad(back, (card_w, card_h), color=(255, 255, 255))

    pad = 40
    gap = 36
    canvas = Image.new("RGB", (card_w + 2 * pad, card_h * 2 + 2 * pad + gap), (255, 255, 255))
    canvas.paste(front, (pad, pad))
    canvas.paste(back, (pad, pad + card_h + gap))

    out = save_under_kb(canvas, target_kb)
    return send_file(out, mimetype="image/jpeg", as_attachment=True, download_name=f"aadhaar_merged_{target_kb}kb.jpg")

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)

