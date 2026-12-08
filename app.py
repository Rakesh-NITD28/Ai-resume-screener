import shutil
import tempfile
from pathlib import Path

from flask import Flask, render_template, request

from resume_main import parse_job, parse_resume, final_score, read_resume

app = Flask(__name__)


def get_score(candidate):
    return candidate["score"]


@app.route("/", methods=["GET", "POST"])
def home():
    if request.method == "GET":
        return render_template("index.html")

    jd_text = request.form.get("jd", "").strip()
    files = [f for f in request.files.getlist("resumes") if f.filename]

    if not jd_text or not files:
        return render_template("index.html", error="Please add a job description and at least one resume.", jd=jd_text)

    try:
        job = parse_job(jd_text)  # LLM 1 (once)
    except Exception as e:
        return render_template("index.html", error=f"Could not read the job description: {e}", jd=jd_text)

    results = []
    skipped = []
    temp_folder = Path(tempfile.mkdtemp())

    for i, file in enumerate(files):
        original_name = Path(file.filename).name
        suffix = Path(original_name).suffix.lower()

        if suffix not in [".pdf", ".docx"]:
            skipped.append(original_name + " (only PDF/DOCX supported)")
            continue

        temp_path = temp_folder / f"resume_{i}{suffix}"
        file.save(temp_path)

        try:
            text = read_resume(temp_path)
            if not text.strip():
                skipped.append(original_name + " (scanned or empty)")
                continue

            resume = parse_resume(text)        # LLM 2
            result = final_score(job, resume)  # LLM 3

            results.append({
                "name": resume.name or Path(original_name).stem,
                "score": result.score,
                "matching": result.matching_skills,
                "missing": result.missing_skills,
                "verdict": result.verdict,
            })
        except Exception as e:
            skipped.append(f"{original_name} (could not be read, try again)")

    shutil.rmtree(temp_folder, ignore_errors=True)

    results.sort(key=get_score, reverse=True)
    return render_template("index.html", results=results, skipped=skipped, job=job, jd=jd_text)


if __name__ == "__main__":
    app.run(debug=False)