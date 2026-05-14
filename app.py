from flask import Flask, request, jsonify, render_template
import os
import re
import io

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 10 * 1024 * 1024  # 10 MB limit

# ── Industry skill taxonomy ────────────────────────────────────────────────────
SKILL_CATEGORIES = {
    "Programming Languages": [
        "python", "java", "javascript", "typescript", "c++", "c#", "ruby",
        "go", "rust", "kotlin", "swift", "r", "scala", "php", "dart"
    ],
    "Web & Frontend": [
        "html", "css", "react", "vue", "angular", "next.js", "svelte",
        "tailwind", "bootstrap", "sass", "webpack", "vite", "jquery"
    ],
    "Backend & APIs": [
        "flask", "django", "fastapi", "express", "spring", "node.js",
        "rest api", "graphql", "grpc", "microservices", "api"
    ],
    "Data & AI": [
        "machine learning", "deep learning", "data analysis", "data science",
        "nlp", "computer vision", "tensorflow", "pytorch", "keras",
        "scikit-learn", "pandas", "numpy", "matplotlib", "seaborn",
        "tableau", "power bi", "statistics"
    ],
    "Databases": [
        "sql", "mysql", "postgresql", "mongodb", "redis", "sqlite",
        "oracle", "elasticsearch", "cassandra", "dynamodb", "firebase"
    ],
    "DevOps & Cloud": [
        "docker", "kubernetes", "aws", "azure", "gcp", "ci/cd",
        "jenkins", "github actions", "terraform", "linux", "bash", "git"
    ],
    "Soft Skills": [
        "communication", "teamwork", "leadership", "problem solving",
        "agile", "scrum", "project management", "collaboration"
    ]
}

ALL_SKILLS = {skill for skills in SKILL_CATEGORIES.values() for skill in skills}

IMPROVEMENT_TIPS = {
    "machine learning": "Add ML project experience with metrics (accuracy, F1-score).",
    "docker": "Include containerisation experience; Docker is essential in modern stacks.",
    "kubernetes": "Kubernetes expertise is highly valued for cloud-native roles.",
    "aws": "AWS certification or project examples significantly boost cloud roles.",
    "sql": "Mention specific databases (PostgreSQL, MySQL) and query optimisation work.",
    "react": "Showcase React projects with state management (Redux, Zustand).",
    "python": "Highlight Python projects with libraries used (NumPy, Pandas, Flask).",
    "git": "List version control practices: branching, PRs, code reviews.",
    "typescript": "TypeScript is now expected in most modern JS projects.",
    "deep learning": "Add deep learning frameworks (TensorFlow/PyTorch) and model architectures.",
    "data analysis": "Include data storytelling and visualisation tools like Tableau or Power BI.",
    "agile": "Mention Agile/Scrum methodologies and sprint planning experience.",
    "ci/cd": "DevOps pipelines (GitHub Actions, Jenkins) are core hiring criteria.",
    "graphql": "GraphQL is increasingly preferred over REST in new APIs.",
    "postgresql": "Mention query optimisation, indexing, and schema design.",
    "communication": "Add examples of cross-functional collaboration or technical presentations.",
}

GENERIC_TIPS = [
    "Quantify your achievements with metrics (e.g., 'reduced load time by 40%').",
    "Tailor each resume section to match keywords in the job description.",
    "Add links to GitHub repositories, live projects, or a personal portfolio.",
    "List certifications (AWS, Google Cloud, Coursera) relevant to the role.",
    "Keep formatting clean and ATS-friendly — avoid tables inside PDFs.",
    "Include a concise professional summary highlighting your top 3 strengths.",
]

# ── Helpers ────────────────────────────────────────────────────────────────────

def extract_text_from_pdf(file_bytes: bytes) -> str:
    try:
        from pypdf import PdfReader
        reader = PdfReader(io.BytesIO(file_bytes))
        return " ".join(page.extract_text() or "" for page in reader.pages)
    except Exception as e:
        raise ValueError(f"Could not read PDF: {e}")


def normalise(text: str) -> str:
    return text.lower()


def find_skills(text: str) -> set:
    text_lower = normalise(text)
    found = set()
    for skill in ALL_SKILLS:
        pattern = r'\b' + re.escape(skill) + r'\b'
        if re.search(pattern, text_lower):
            found.add(skill)
    return found


def categorise_skills(skills: set) -> dict:
    result = {}
    for cat, cat_skills in SKILL_CATEGORIES.items():
        matched = [s for s in cat_skills if s in skills]
        if matched:
            result[cat] = matched
    return result


def build_suggestions(missing: set) -> list:
    tips = []
    for skill in missing:
        if skill in IMPROVEMENT_TIPS:
            tips.append(IMPROVEMENT_TIPS[skill])
    # Always pad with generic tips up to 6 total
    for tip in GENERIC_TIPS:
        if len(tips) >= 6:
            break
        if tip not in tips:
            tips.append(tip)
    return tips[:6]


def strength_areas(resume_skills: set) -> list:
    areas = []
    for cat, cat_skills in SKILL_CATEGORIES.items():
        matched = [s for s in cat_skills if s in resume_skills]
        if len(matched) >= 2:
            areas.append({
                "category": cat,
                "skills": matched,
                "count": len(matched),
                "total": len(cat_skills)
            })
    return sorted(areas, key=lambda x: x["count"], reverse=True)[:4]


def analyse(resume_text: str, jd_text: str) -> dict:
    resume_skills = find_skills(resume_text)
    jd_skills = find_skills(jd_text) if jd_text.strip() else ALL_SKILLS.copy()

    # JD-relevant skills the resume is missing
    matched = resume_skills & jd_skills
    missing = jd_skills - resume_skills

    # Score: weighted by category depth
    total_jd = len(jd_skills) or 1
    match_pct = round((len(matched) / total_jd) * 100, 1)
    # Clamp to 95 max so there's always room to improve
    match_pct = min(match_pct, 95.0)

    return {
        "match_percentage": match_pct,
        "matched_skills": sorted(matched),
        "missing_skills": sorted(missing)[:20],
        "skill_categories": categorise_skills(resume_skills),
        "strength_areas": strength_areas(resume_skills),
        "suggestions": build_suggestions(missing),
        "total_resume_skills": len(resume_skills),
        "total_jd_skills": len(jd_skills),
    }


# ── Routes ─────────────────────────────────────────────────────────────────────

@app.route("/")
def index():
    return render_template("index.html")


@app.route("/analyse", methods=["POST"])
def analyse_resume():
    resume_text = ""

    # PDF upload
    if "resume_pdf" in request.files:
        pdf = request.files["resume_pdf"]
        if pdf.filename:
            try:
                resume_text = extract_text_from_pdf(pdf.read())
            except ValueError as e:
                return jsonify({"error": str(e)}), 400

    # Plain-text fallback
    if not resume_text:
        resume_text = request.form.get("resume_text", "")

    if not resume_text.strip():
        return jsonify({"error": "Please upload a PDF or paste your resume text."}), 400

    jd_text = request.form.get("job_description", "")
    result = analyse(resume_text, jd_text)
    return jsonify(result)


if __name__ == "__main__":
    app.run(debug=True, port=5000)