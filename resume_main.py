#-------------------import------------------------------

import os
import json
import time
from pathlib import Path

from groq import Groq,RateLimitError
from dotenv import load_dotenv
from pydantic import BaseModel
import fitz
from docx import Document

##-----------------setup-------------------------------------

load_dotenv()
my_api_key=os.getenv("GROQ_API_KEY")
if not my_api_key:
    raise ValueError("there is no api key")
client=Groq(api_key=my_api_key)
model="openai/gpt-oss-120b"

##-----------------job description----------------------------
job_description = """
Job Title: Junior Software Developer (Fresher)

Company: BrightPath Technologies
Location: Pune / Remote
Employment Type: Full-time
Experience: 0 to 1 year (Freshers welcome)

About the Role
We are looking for enthusiastic fresher graduates who love coding and want to build a career in software development. You will work with a friendly team, learn on the job, and contribute to real projects from day one. No prior industry experience is needed, a good foundation and a few projects are enough.

Key Responsibilities
- Write clean and simple code in Python, Java, C++ or JavaScript.
- Help build and maintain small web applications and APIs.
- Work with databases to store and fetch data using SQL.
- Fix bugs and test features under guidance of senior developers.
- Use Git and GitHub to manage code with the team.
- Learn new tools and technologies as the project needs.
- Communicate progress clearly in daily team meetings.

Basic Qualifications
- Knowledge of at least one programming language such as Python, Java, C, C++ or JavaScript.
- Basic understanding of Data Structures and Algorithms.
- Basic knowledge of SQL or any database (MySQL, MongoDB).
- Familiarity with HTML and CSS.
- Pursuing or completed B.Tech / BCA / MCA / B.Sc in Computer Science, IT or a related field.
- Good communication skills and willingness to learn.

Preferred Qualifications (not mandatory)
- One or two academic or personal projects.
- Basic knowledge of Git and GitHub.
- Familiarity with React, Node.js or any web framework.
- Internship experience (any duration).
- Basic knowledge of Object-Oriented Programming.
- Participation in coding contests, hackathons or open source.

Selection Process
1. Resume screening
2. Basic coding test (DSA fundamentals)
3. Technical interview (projects and basics)
4. HR discussion
"""

##-------------------------Models----------------------------
class JobD(BaseModel):
    role: str
    required_skills: list[str]
    preferred_skills: list[str]
    minimum_experience: float | None
    education_requirements: list[str]
    responsibilities: list[str]


class Experience(BaseModel):
    company: str | None = None
    role: str | None = None
    duration: str | None = None
    description: str | None = None
    skills_used: list[str] = []

class Project(BaseModel):
    name: str | None = None
    description: str | None = None
    tech_stack: list[str] = []

class Resume(BaseModel):
    name: str | None = None
    email: str | None = None
    phone: str | None = None
    total_experience_years: float | None = None
    skills: list[str] = []
    experiences: list[Experience] = []
    education: list[str] = []
    projects: list[Project] = []
    certifications: list[str] = []


class MatchResult(BaseModel):
    candidate_name: str | None = None
    score: float
    matching_skills: list[str] = []
    missing_skills: list[str] = []
    experience_met: bool
    verdict: str

class Education(BaseModel):
    degree: str | None = None
    college: str | None = None
    year: str | None = None

#---------------------helper:llm call----------------------
# def ask_ai(system_prompt,user_prompt,model_cls):
#     response=client.chat.completions.create(
#         model=model,
#         messages=[
#             {"role":"system","content":system_prompt},
#             {"role": "user", "content": user_prompt},
#         ],
#         response_format={"type": "json_object"},
#     )
#     data=json.loads(response.choices[0].message.content)
#     return model_cls(**data)


def ask_ai(system_prompt, user_prompt, model_cls):
    for attempt in range(5):
        try:
            response = client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                response_format={"type": "json_object"},
            )
            data = json.loads(response.choices[0].message.content)
            return model_cls(**data)

        except RateLimitError:
            wait = 5 * (attempt + 1)      # 5, 10, 15, 20 seconds
            print(f"Rate limit hit, waiting {wait}s...")
            time.sleep(wait)

    raise RuntimeError("Rate limit: please try again in a minute.")

##-------------------LLM 1:job description--------------------------
def parse_job(jd_text):
    system_prompt = f"""
    You are an expert HR assistant.
    Extract structured information from the job description.

    Return ONLY valid JSON matching this schema:
    {JobD.model_json_schema()}

        Rules:
    1. Do NOT return the schema itself (no "properties", "title", "type").
    2. Fill it with real data from the job description.
    3. If minimum experience is not mentioned, return null.
    4. If a list has no information, return an empty list.
    5. Do not invent information.
    6. required_skills and preferred_skills must be SHORT skill names
       (1 to 3 words each), like "Python", "SQL", "Git", "HTML", "CSS", "DSA".
       Never copy full sentences from the job description.
    7. Soft skills (communication, eagerness to learn) must NOT be in required_skills.
    """
    user_prompt = f"Analyze this job description:\n\n{jd_text}"
    return ask_ai(system_prompt, user_prompt, JobD)

#----------------------------- LLM 2: resume-----------------------------
def parse_resume(resume_text):
    system_prompt = f"""
    You are an expert resume parser.
    Extract information based on meaning, not only section headings.
    Internships go inside experiences.
    Skills may appear anywhere in the resume.

    Return ONLY valid JSON matching this schema:
    {Resume.model_json_schema()}

    Rules:
    1. Do not invent information.
    2. If a value is not available, return null.
    3. If a list has no information, return an empty list.
    4. Do NOT return the schema itself, fill it with real data.
    """
    user_prompt = f"Parse this resume:\n\n{resume_text}"
    return ask_ai(system_prompt, user_prompt, Resume)

#-------------------LLM 3:matching---------------------
def final_score(job, resume):
    system_prompt = f"""
    You are a strict HR recruiter.
    Compare the candidate's resume with the job requirements.
    Treat equivalent skills as a match (React.js = React).
    Weigh required skills more than preferred skills.
    Do not invent information.

    Return ONLY valid JSON matching this schema:
    {MatchResult.model_json_schema()}

    Rules:
    - score is a number from 0 to 100.
    - matching_skills / missing_skills refer to the job's required skills.
    - experience_met is true if the candidate meets the minimum experience.
    - verdict is one short sentence.
    - Do NOT return the schema itself, fill it with real data.
    -    - matching_skills and missing_skills must use the short skill names from the job's required_skills.
    """
    user_prompt = f"""
    JOB:
    {job.model_dump_json(indent=2)}

    CANDIDATE RESUME:
    {resume.model_dump_json(indent=2)}
    """
    return ask_ai(system_prompt, user_prompt, MatchResult)

#---------------------------file reading-------------------

def read_resume(file_path):
    suffix = file_path.suffix.lower()
    text = ""

    if suffix == ".pdf":
        doc = fitz.open(file_path)
        for page in doc:
            text += page.get_text()

    elif suffix == ".docx":
        document = Document(file_path)
        for paragraph in document.paragraphs:
            text += paragraph.text + "\n"

    return text

#-------------------------------sort helper--------------------
def get_score(candidate):
    return candidate["score"]

# def main():
#     # Step 1: JD ek baar parse karo
#     job = parse_job(job_description)
#     print("Role:", job.role)
#     print("Required skills:", job.required_skills)
#     print("Min experience:", job.minimum_experience)

#     #step 2 resume process karo each
#     all_results = []
#     resume_folder = Path("resumes")

#     for file_path in resume_folder.iterdir():
#         if file_path.suffix.lower() not in [".pdf", ".docx"]:
#             continue

#         print("\nProcessing:", file_path.name)

#         try:
#             text = read_resume(file_path)
#             if not text.strip():
#                 print("Empty text (scanned PDF?), skipping")
#                 continue

#             resume = parse_resume(text)        # LLM2
#             time.sleep(5)
#             result = final_score(job, resume)  # LLM3
#             time.sleep(5)

#         except Exception as e:
#             print("Failed:", file_path.name, "->", e)
#             continue

#         print("Score:", result.score)
#         all_results.append({
#             "name": resume.name or file_path.stem,
#             "score": result.score,
#             "matching": result.matching_skills,
#             "missing": result.missing_skills,
#             "verdict": result.verdict,
#         })
#         if not all_results:
#            print("no resume is there")
#            return

#         #step 3 sort desending order
#         all_results.sort(key=get_score, reverse=True)

#         #step 4: ranking print
#         print("\n" + "=" * 40)
#     print("RANKING")
#     print("=" * 40)
#     rank = 1
#     for c in all_results:
#         print(rank, c["name"], "-", c["score"])
#         print("Matching:", c["matching"])
#         print("Missing:", c["missing"])
#         print("Verdict:", c["verdict"])
#         print()
#         rank = rank + 1

#     # Step 5: top 2 aur lowest 2
#     print("TOP 2")
#     for c in all_results[:2]:
#         print(c["name"], c["score"])

#     print("\nLOWEST 2")
#     for c in all_results[-2:]:
#         print(c["name"], c["score"])


# if __name__ == "__main__":
#     main()
