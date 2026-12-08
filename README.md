# AI Resume Screener

![Python](https://img.shields.io/badge/Python-3.11-blue)
![Flask](https://img.shields.io/badge/Flask-black)
![Groq](https://img.shields.io/badge/LLM-Groq-orange)
![Deployed](https://img.shields.io/badge/Deployed-Render-green)

Rank candidates by matching their resumes against a job description. Paste a JD, upload resumes (one file, many files, or a whole folder), and get every candidate scored, ranked and explained.

**Live demo:** https://ai-resume-screener-x26i.onrender.com

> The free server sleeps when idle, so the first load can take 30 to 60 seconds.

## Screenshots

**Ranking results**

![Ranking](screenshots/demo.png)

**Input (job description and resume upload)**

![Input](screenshots/input.png)

## Why I built this

Reading 50 resumes for one role is slow and inconsistent. This tool does the first pass: it reads the job description and every resume, compares them, and shows who matches best and why, so a recruiter can spend time on the right people.

## Features

- Upload a single resume, multiple resumes, or an entire folder
- Supports PDF and DOCX
- Match score from 0 to 100 for each candidate
- Matching and missing skills shown per candidate
- Short verdict explaining each score
- Ranked results with summary stats (candidates ranked, top score, average)
- One-click sample job description
- Skips scanned or corrupt files without crashing and tells you which ones
- Automatic retry when the API rate limit is hit
- Uploaded files are deleted from the server after processing

## How it works

```
Job description   -> LLM 1 -> structured job requirements
Resume (PDF/DOCX) -> text  -> LLM 2 -> structured resume data
Job + Resume      ->          LLM 3 -> score, matching skills, missing skills, verdict
All candidates    -> sorted by score -> ranking page
```

1. **Parse the job:** the JD is converted into role, required skills, preferred skills and minimum experience.
2. **Parse each resume:** text is extracted (PyMuPDF for PDF, python-docx for DOCX) and turned into structured data (skills, experience, education, projects).
3. **Match:** the job and resume are compared and a score with reasoning is returned.
4. **Rank:** candidates are sorted by score and shown as cards.

Every LLM response is validated with Pydantic models, so the output always has a predictable shape.

## Tech stack

| Area | Tools |
|---|---|
| Language | Python 3.11 |
| Web | Flask, Gunicorn, HTML, CSS |
| LLM | Groq API (`openai/gpt-oss-120b`) |
| Validation | Pydantic |
| File parsing | PyMuPDF, python-docx |
| Hosting | Render |

## Project structure

```
Ai-resume-screener/
├── app.py              # Flask app: routes, upload handling
├── resume_main.py      # Core logic: parsing, scoring, file reading
├── templates/
│   └── index.html      # UI
├── static/
│   └── style.css       # Styles
├── screenshots/
│   ├── demo.png
│   └── input.png
├── requirements.txt
└── .env                # API key (not committed)
```

## Run locally

**1. Clone and install**

```bash
git clone https://github.com/Rakesh-NITD28/Ai-resume-screener.git
cd Ai-resume-screener
pip install -r requirements.txt
```

**2. Add your API key**

Create a `.env` file in the project folder:

```
GROQ_API_KEY=your_groq_api_key
```

Get a free key from [console.groq.com](https://console.groq.com).

**3. Start the app**

```bash
python app.py
```

Open http://127.0.0.1:5000

## Deploy (Render)

| Setting | Value |
|---|---|
| Build command | `pip install -r requirements.txt` |
| Start command | `gunicorn app:app --timeout 300 --workers 1` |
| Environment variables | `GROQ_API_KEY`, `PYTHON_VERSION=3.11.9` |

## Limitations

- Scanned (image-only) PDFs are skipped because they need OCR
- Old `.doc` files are not supported, convert to `.docx` first
- The free Groq tier has a tokens-per-minute limit, so large batches are slow
- Scores come from an LLM and can vary slightly between runs
- This is a first filter only. Final hiring decisions should be made by a human, and scores should not be based on name, gender, college or other personal details

## Roadmap

- [ ] Formula-based scoring for more stable results
- [ ] OCR support for scanned PDFs
- [ ] Export ranking to CSV or Excel
- [ ] Multiple saved JD templates
- [ ] Separate weights for required and preferred skills.

## Author

**Rakesh Kumar Shaw**
B.Tech CSE, NIT Durgapur
GitHub: [@Rakesh-NITD28](https://github.com/Rakesh-NITD28)