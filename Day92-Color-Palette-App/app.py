import base64
import io
from collections import Counter

import numpy as np
from flask import Flask, render_template, request
from PIL import Image
from sklearn.cluster import KMeans

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024  # 10 MB upload limit


def rgb_to_hex(rgb: tuple[int, int, int]) -> str:
    return "#{:02x}{:02x}{:02x}".format(*rgb)


def get_top_colors(img: Image.Image, n_colors: int = 8) -> list[dict]:
    # Resize for fast clustering while preserving overall color distribution
    resized = img.convert("RGB")
    resized.thumbnail((200, 200))

    pixels = np.array(resized).reshape(-1, 3)

    # Guard against images with fewer unique colors than requested
    unique_count = len(np.unique(pixels, axis=0))
    k = max(1, min(n_colors, unique_count))

    kmeans = KMeans(n_clusters=k, n_init="auto", random_state=42)
    labels = kmeans.fit_predict(pixels)
    centers = kmeans.cluster_centers_.astype(int)

    counts = Counter(labels)
    total = len(labels)

    palette = []
    for label, count in counts.most_common():
        r, g, b = (int(c) for c in centers[label])
        palette.append(
            {
                "hex": rgb_to_hex((r, g, b)),
                "rgb": f"rgb({r}, {g}, {b})",
                "percent": round((count / total) * 100, 1),
            }
        )
    return palette


def image_to_data_url(img: Image.Image) -> str:
    preview = img.copy()
    preview.thumbnail((600, 600))
    buf = io.BytesIO()
    preview.save(buf, format="PNG")
    encoded = base64.b64encode(buf.getvalue()).decode("ascii")
    return f"data:image/png;base64,{encoded}"


@app.route("/", methods=["GET", "POST"])
def index():
    palette = None
    preview_url = None
    error = None
    n_colors = 8

    if request.method == "POST":
        file = request.files.get("image")
        raw_n = request.form.get("num_colors", "8")
        try:
            n_colors = max(1, min(20, int(raw_n)))
        except ValueError:
            n_colors = 8

        if not file or file.filename == "":
            error = "Please select an image file."
        else:
            try:
                img = Image.open(file.stream)
                palette = get_top_colors(img, n_colors=n_colors)
                preview_url = image_to_data_url(img)
            except Exception:
                error = "Could not read that file as an image. Try PNG, JPG, or WEBP."

    return render_template(
        "index.html",
        palette=palette,
        preview_url=preview_url,
        error=error,
        n_colors=n_colors,
    )


if __name__ == "__main__":
    app.run(debug=True)