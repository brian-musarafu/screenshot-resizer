from flask import Flask, render_template, request, send_file
from PIL import Image, ImageOps
import os
import shutil
import zipfile
import json
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = "uploads"

# Load platform sizes
with open("config.json") as f:
    CONFIG = json.load(f)

def resize_images(files, platform="both", img_format="png", output_folder="output"):
    if os.path.exists(output_folder):
        shutil.rmtree(output_folder)
    os.makedirs(output_folder)

    if platform == "ios":
        sizes = CONFIG["ios"]
    elif platform == "android":
        sizes = CONFIG["android"]
    else:
        sizes = {**CONFIG["ios"], **CONFIG["android"]}

    for file in files:
        filename = secure_filename(file.filename)
        img = Image.open(file)
        base_name = os.path.splitext(filename)[0]

        for name, size in sizes.items():
            # Resize while preserving aspect ratio and fill extra space with white
            resized = ImageOps.contain(img, tuple(size))
            final_img = Image.new("RGB", tuple(size), (255, 255, 255))
            final_img.paste(resized, ((size[0]-resized.width)//2, (size[1]-resized.height)//2))

            # Ensure JPG images are converted to RGB
            out_path = os.path.join(output_folder, f"{platform}_{name}_{base_name}.{img_format.lower()}")
            if img_format.lower() == "jpg":
                final_img = final_img.convert("RGB")
            final_img.save(out_path, format=img_format.upper())

    # Zip all resized images
    zip_filename = f"{platform}_screenshots_{img_format}.zip"
    with zipfile.ZipFile(zip_filename, 'w', zipfile.ZIP_DEFLATED) as zipf:
        for root, _, files in os.walk(output_folder):
            for file in files:
                file_path = os.path.join(root, file)
                arcname = os.path.relpath(file_path, output_folder)
                zipf.write(file_path, arcname)

    return zip_filename

@app.route("/", methods=["GET", "POST"])
def index():
    zip_file = None
    if request.method == "POST":
        platform = request.form.get("platform")
        img_format = request.form.get("img_format")
        uploaded_files = request.files.getlist("screenshots")

        if uploaded_files:
            zip_file = resize_images(uploaded_files, platform, img_format)

    return render_template("index.html", zip_file=zip_file)

@app.route("/download/<filename>")
def download(filename):
    return send_file(filename, as_attachment=True)

if __name__ == "__main__":
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    app.run(debug=True)
