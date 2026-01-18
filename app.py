from __future__ import annotations

import os
import tempfile
import uuid
from typing import Dict, Set

from flask import Flask, jsonify, render_template, request, send_file
from pdf2image import convert_from_path

from main import build_planner, build_sample

app = Flask(__name__)

DEFAULT_SECTIONS = ["YEAR", "MONTHS", "WEEKS", "DAYS", "DIARY", "NOTES"]
JOBS: Dict[str, Dict[str, str]] = {}


@app.get("/")
def index():
    return render_template("index.html", sections=DEFAULT_SECTIONS)


@app.post("/generate")
def generate():
    year = int(request.form.get("year", "2026"))
    accent = request.form.get("accent", "#595e48")
    light_accent = request.form.get("light_accent", "#8f947c")
    include: Set[str] = set(request.form.getlist("sections"))
    orientation = request.form.get("orientation", "portrait")

    if not include:
        return "Select at least one section.", 400

    job_id = uuid.uuid4().hex
    job_dir = tempfile.mkdtemp(prefix="planner_preview_")
    output_path = os.path.join(job_dir, f"planner_{year}.pdf")

    build_planner(output_path, year, accent, light_accent, include, orientation)

    return send_file(output_path, as_attachment=True, download_name=f"planner_{year}.pdf")


@app.post("/preview-sample")
def preview_sample():
    year = int(request.form.get("year", "2026"))
    accent = request.form.get("accent", "#595e48")
    light_accent = request.form.get("light_accent", "#8f947c")
    include: Set[str] = set(request.form.getlist("sections"))
    orientation = request.form.get("orientation", "portrait")

    if not include:
        include = set(DEFAULT_SECTIONS)

    job_id = uuid.uuid4().hex
    job_dir = tempfile.mkdtemp(prefix="planner_sample_")
    output_path = os.path.join(job_dir, f"planner_sample_{year}.pdf")

    build_sample(output_path, year, accent, light_accent, include, orientation)

    images = convert_from_path(output_path, dpi=140)
    image_names = []
    labels = []
    order = ["YEAR", "MONTHS", "WEEKS", "DAYS", "DIARY", "NOTES"]
    for key in order:
        if key in include:
            labels.append(key.title())
    for i, img in enumerate(images, start=1):
        name = f"sample_{i:02d}.png"
        img.save(os.path.join(job_dir, name), "PNG")
        image_names.append(name)

    JOBS[job_id] = {"dir": job_dir, "pdf": output_path}
    payload = {
        "job_id": job_id,
        "images": [{"label": labels[i], "file": image_names[i]} for i in range(len(image_names))],
    }
    return jsonify(payload)


@app.get("/preview/<job_id>/<filename>")
def preview_file(job_id: str, filename: str):
    job = JOBS.get(job_id)
    if not job:
        return "Preview not found", 404
    path = os.path.join(job["dir"], filename)
    if not os.path.exists(path):
        return "File not found", 404
    return send_file(path)


@app.get("/download/<job_id>")
def download(job_id: str):
    job = JOBS.get(job_id)
    if not job:
        return "File not found", 404
    year = os.path.basename(job["pdf"]).split("_")[-1].split(".")[0]
    filename = f"planner_{year}.pdf"
    return send_file(job["pdf"], as_attachment=True, download_name=filename)


if __name__ == "__main__":
    app.run(debug=True, host="127.0.0.1", port=5000)
