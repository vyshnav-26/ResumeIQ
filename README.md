# ResumeIQ v2 — AI-Powered Resume Analyzer & ATS Readiness Engine

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)
[![Flask](https://img.shields.io/badge/Flask-3.0%2B-black.svg)](https://flask.palletsprojects.com/)
[![Ollama](https://img.shields.io/badge/Local%20LLM-Ollama-purple.svg)](https://ollama.com/)
[![Gemini](https://img.shields.io/badge/Hosted%20Fallback-Gemini%202.5-orange.svg)](https://ai.google.dev/)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](#license)

**ResumeIQ v2** is a modern, privacy-focused resume analysis and optimization platform. It combines programmatic PDF layout inspection with structured Large Language Model (LLM) intelligence to evaluate resumes against applicant tracking systems (ATS) and specific job descriptions.

Whether you run it fully offline using **Ollama** or via **Google Gemini**, ResumeIQ identifies formatting pitfalls, extracts skills, scores hiring readiness, and generates targeted, high-impact bullet point rewrites.

---

## Table of Contents

- [Key Features](#key-features)
- [Architecture & Processing Pipeline](#architecture--processing-pipeline)
- [Tech Stack](#tech-stack)
- [Prerequisites](#prerequisites)
- [Quick Start & Installation](#quick-start--installation)
  - [1. Clone and Navigate](#1-clone-and-navigate)
  - [2. Create a Virtual Environment](#2-create-a-virtual-environment)
  - [3. Install Dependencies](#3-install-dependencies)
  - [4. Configure Environment Variables](#4-configure-environment-variables)
  - [5. Set Up LLM Providers (Ollama or Gemini)](#5-set-up-llm-providers-ollama-or-gemini)
  - [6. Run the Application](#6-run-the-application)
- [Environment Configuration](#environment-configuration)
- [Project Structure](#project-structure)
- [How It Works](#how-it-works)
  - [Programmatic ATS Diagnostics](#programmatic-ats-diagnostics)
  - [Multi-Dimensional Scoring](#multi-dimensional-scoring)
  - [Three-Tier Failover Engine](#three-tier-failover-engine)
- [API Reference](#api-reference)
- [Roadmap & Future Enhancements](#roadmap--future-enhancements)
- [Troubleshooting](#troubleshooting)
- [License](#license)

---

## Key Features

- **Structural ATS Diagnostics (Zero Guesswork)**:
  - **Multi-Column Detection**: Uses horizontal word coordinate clustering (`bimodal gap detection`) to detect multi-column resumes that scramble ATS parsers.
  - **Embedded Table & Image Scanning**: Detects tables with `pdfplumber` and embedded raster images with `PyMuPDF`.
  - **Font Compatibility**: Flags non-standard or custom fonts that can disrupt character encoding.
  - **Link Parsing**: Identifies hyperlinks and checks whether anchor texts match target URLs.
- **AI-Powered Job Description Fit**:
  - Compares resume text against any target job description (or general industry benchmarks if omitted).
  - Categorizes matched skills and highlights high-priority missing skills.
  - Estimates candidate seniority level (Junior, Mid, Senior, Lead).
  - Generates an executive candidate fit summary narrative.
- **Actionable Bullet Rewrites & Writing Checks**:
  - Rewrites passive, task-oriented bullet points into metric-driven XYZ-format statements (`Accomplished [X], as measured by [Y], by doing [Z]`).
  - Audits summary placement, education hierarchy, verb density, and active voice.
- **Three-Tier Failover Architecture**:
  1. **Local Ollama** (default, private, offline-first with strict JSON Schema enforcement).
  2. **Google Gemini 2.5 Flash** (automatic hosted fallback if Ollama is unreachable).
  3. **Deterministic Heuristic Fallback** (regex keyword taxonomy engine if no LLM is available).
- **Persistent Local Cache**:
  - LLM query results are hashed and cached to disk (`backend/cache/`) to eliminate repeated inference overhead.
- **Modern Interactive Dashboard**:
  - Dark-themed glassmorphism interface with Chart.js radar and bar visualizations.
  - Real-time side-by-side bullet point comparisons with one-click copy buttons.

---

## Architecture & Processing Pipeline

```mermaid
flowchart TD
    User([User Uploads Resume & Optional JD]) --> Ingest[Flask Route: /analyse]

    subgraph Parsing [1. Document Parsing]
        Ingest --> PyMuPDF[PyMuPDF / fitz: Text, Fonts, Images, Word Coordinates]
        Ingest --> PDFPlumber[pdfplumber: Table Detection]
    end

    subgraph ATSCheck [2. Deterministic ATS Analysis]
        PyMuPDF & PDFPlumber --> ATSLogic[backend/services/ats.py]
        ATSLogic --> LayoutCheck[Bimodal Multi-Column Check]
        ATSLogic --> FontCheck[Font & Image Audits]
        ATSLogic --> ATSScore[Compute ATS Parseability Score]
    end

    subgraph LLMOrchestration [3. Structured LLM Engine]
        Ingest --> LLMClient[backend/services/llm.py]
        LLMClient --> ProviderSelect{Ollama Online?}
        ProviderSelect -- Yes --> Ollama[Ollama: llama3.1:8b]
        ProviderSelect -- No & Has Key --> Gemini[Google Gemini: gemini-2.5-flash]
        ProviderSelect -- Both Unavailable --> Heuristic[Deterministic Fallback: taxonomy.py]
        
        Ollama & Gemini --> P1[Skill Extraction]
        Ollama & Gemini --> P2[JD Fit & Seniority Scoring]
        Ollama & Gemini --> P3[Actionable Rewrites & Writing Checks]
    end

    subgraph Aggregation [4. Scoring & Dashboard UI]
        ATSScore & P1 & P2 & P3 & Heuristic --> Scorer[backend/services/scorer.py]
        Scorer --> Composite[Weighted Composite Hiring Readiness Score]
        Composite --> UI[Web Dashboard / JSON Response]
    end
```

---

## Tech Stack

| Layer | Technologies |
| :--- | :--- |
| **Backend Framework** | Python 3.10+, Flask 3.0, Gunicorn |
| **PDF Extraction & Layout** | PyMuPDF (Fitz), pdfplumber |
| **Validation & Schema** | Pydantic v2 |
| **LLM Inference** | Ollama (`openai` Python SDK client), Google Generative AI (`google-generativeai`) |
| **Frontend UI** | HTML5, CSS3 (Custom Glassmorphism), Vanilla JavaScript, Chart.js CDN |

---

## Prerequisites

- **Python 3.10+** installed on your system.
- *(Recommended)* **[Ollama](https://ollama.com/)** running locally with model `llama3.1:8b` (or any preferred model).
- *(Optional)* A **Google Gemini API Key** if you wish to use cloud fallback without running local models.

---

## Quick Start & Installation

### 1. Clone and Navigate

```bash
git clone <repository-url>
cd ResumeIQ-v2
```

### 2. Create a Virtual Environment

**On Windows (PowerShell):**
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

**On macOS / Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Copy the example environment file and adjust your settings:

**On Windows:**
```powershell
copy .env.example .env
```

**On macOS / Linux:**
```bash
cp .env.example .env
```

### 5. Set Up LLM Providers (Ollama or Gemini)

ResumeIQ selects its AI provider automatically in this order:

#### Option A: Local Ollama (Recommended)
1. Install [Ollama](https://ollama.com/).
2. Pull the default model:
   ```bash
   ollama pull llama3.1:8b
   ```
3. Ensure Ollama is running (`http://localhost:11434`). ResumeIQ will auto-detect it.

#### Option B: Google Gemini Cloud Fallback
If you don't want to run models locally, add your Gemini API key in `.env`:
```env
GEMINI_API_KEY=your_gemini_api_key_here
GEMINI_MODEL=gemini-2.5-flash
```

> **Note**: If neither Ollama nor a Gemini API key is detected, ResumeIQ gracefully switches to its built-in regex heuristic engine.

### 6. Run the Application

```bash
python app.py
```

Open your browser and navigate to:
```
http://127.0.0.1:5000
```

---

## Environment Configuration

All settings can be customized through environment variables or inside your `.env` file:

| Variable | Default Value | Description |
| :--- | :--- | :--- |
| `FLASK_HOST` | `127.0.0.1` | Host address to bind the web server |
| `FLASK_PORT` | `5000` | Port for the web server |
| `FLASK_DEBUG` | `True` | Enables Flask auto-reloader and debug output |
| `SECRET_KEY` | `resume_iq_v2_secret_key_dev` | Flask application secret key |
| `OLLAMA_BASE_URL` | `http://localhost:11434/v1` | Base URL for Ollama's OpenAI-compatible API |
| `OLLAMA_MODEL` | `llama3.1:8b` | Ollama model tag to use for analysis |
| `GEMINI_API_KEY` | *None* | Google Gemini API key for hosted fallback |
| `GEMINI_MODEL` | `gemini-2.5-flash` | Google Gemini model identifier |

---

## Project Structure

```text
ResumeIQ-v2/
├── app.py                      # Application entry point (reads .env & starts server)
├── requirements.txt            # Python dependencies
├── .env.example                # Example configuration template
├── Improvements.txt            # Architectural comparison (v1 vs v2) and roadmap
│
├── backend/
│   ├── app.py                  # Flask app factory (blueprints, error handlers, upload limits)
│   ├── cache/                  # Disk cache for hashed LLM prompt/response JSONs
│   ├── models/
│   │   └── models.py           # Pydantic schemas (Request, Response, LLM outputs)
│   ├── prompts/                # Markdown prompt templates with template variables
│   │   ├── ats_explainer.md
│   │   ├── jd_comparison.md
│   │   ├── rewrite_suggestions.md
│   │   └── skill_extraction.md
│   ├── routes/
│   │   ├── analyse.py          # Core /analyse endpoint orchestrating parsing, ATS & LLM
│   │   ├── auth.py             # Scaffolded authentication routes (/login, /logout)
│   │   └── upload.py           # Scaffolded upload handling
│   ├── services/
│   │   ├── ats.py              # Programmatic ATS audits (tables, images, bimodal columns)
│   │   ├── llm.py              # Dual LLM client (Ollama + Gemini + caching + retry)
│   │   ├── parser.py           # PyMuPDF & pdfplumber document extraction
│   │   └── scorer.py           # Weighted composite scoring & local heuristic fallback
│   └── utils/
│       └── taxonomy.py         # Skill taxonomy, keyword dictionaries & fallback tips
│
├── static/
│   ├── css/
│   │   └── style.css           # Glassmorphic dark styling & responsive layouts
│   └── js/
│       └── main.js             # Client UI logic, file upload, Chart.js rendering
│
└── templates/
    └── index.html              # Single-page dashboard interface
```

---

## How It Works

### Programmatic ATS Diagnostics

Unlike naive analyzers that only count keywords, ResumeIQ audits the physical document geometry:
1. **Bimodal Column Gap Detection**: Iterates through word bounding boxes (`x0, y0, x1, y1`) grouped into horizontal bands. If distinct horizontal clusters are separated by gutter gaps (>35px) on 5+ lines, it triggers a multi-column alert with a 25-point penalty.
2. **Table Extraction**: Uses `pdfplumber.find_tables()`. Complex cell boundaries break reading order in parsers like Taleo and Workday.
3. **Embedded Visual Elements**: Counts raster images via `doc.get_images()`. Graphics cannot be indexed by ATS algorithms and can trigger bias filters.
4. **Font Sanitation**: Compares embedded fonts against a whitelist of ATS-safe typography (Arial, Calibri, Times New Roman, Georgia, Helvetica, Roboto, etc.).

### Multi-Dimensional Scoring

The **Overall Hiring Readiness** metric is computed using an industry-weighted composite formula:

$$\text{Readiness} = (0.35 \times \text{Experience}) + (0.25 \times \text{Skills}) + (0.20 \times \text{ATS Score}) + (0.20 \times \text{Quality})$$

- **Experience (35%)**: Evaluates role progression, responsibilities, and quantified milestones.
- **Skills Match (25%)**: Percentage of required JD competencies evidenced in the resume.
- **ATS Parseability (20%)**: Starts at 100 with deductions for layout violations, tables, and images.
- **Writing Quality (20%)**: Average of 5 metrics: Summary quality, Education placement, Bullet strength, Information density, and Action verbs.

### Three-Tier Failover Engine

```text
[Incoming Analysis Request]
           │
           ▼
[Check Ollama Reachability (2s)] ──(Online)──> Query Ollama (llama3.1:8b)
           │ (Offline)
           ▼
[Check GEMINI_API_KEY] ───────────(Present)──> Query Gemini (gemini-2.5-flash)
           │ (Missing)
           ▼
[Run Local Fallback Engine] ─────────────────> Deterministic Regex Taxonomy
```

---

## API Reference

### `POST /analyse`

Analyzes a resume against an optional job description.

**Content-Type**: `multipart/form-data` or `application/json`

#### Request Parameters:

| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `resume_pdf` | `File` (binary) | Optional* | PDF resume file (up to 15MB) |
| `resume_text` | `String` | Optional* | Plain text resume content |
| `job_description` | `String` | Optional | Job description text (defaults to general benchmark) |

*\* Either `resume_pdf` or `resume_text` must be provided.*

#### Sample Response:

```json
{
  "overall_hiring_readiness": 84.5,
  "match_percentage": 78.0,
  "seniority": "Senior / Lead",
  "fit_narrative": "Strong alignment with backend engineering requirements...",
  "ats_score": 90.0,
  "ats_issues": [
    {
      "issue_type": "Embedded Images",
      "detected": "Found 1 embedded image(s) in the PDF.",
      "why_problem": "ATS systems cannot parse text embedded inside images.",
      "how_to_fix": "Remove profile photos or graphics and use plain text."
    }
  ],
  "matched_skills": [
    { "name": "Python", "reason": "Demonstrated across multiple backend projects" }
  ],
  "missing_skills": [
    { "name": "Kubernetes", "reason": "Mentioned as required in JD but not found" }
  ],
  "writing_checks": {
    "bullets": {
      "score": 80.0,
      "suggestions": [
        {
          "original_text": "Worked on database optimization.",
          "suggested_text": "Optimized PostgreSQL queries and indexing, cutting query latency by 45%.",
          "rationale": "Quantifies performance impact and uses active verb."
        }
      ]
    }
  },
  "is_fallback": false
}
```

---

## Roadmap & Future Enhancements

Tracked in [`Improvements.txt`](Improvements.txt):

- [ ] **User Authentication & Session Management**: Database-backed user profiles, login, and token handling.
- [ ] **Persistent Resume History**: Save, compare, and track scores over time.
- [ ] **Multi-JD Batch Comparison**: Benchmark one resume against multiple job descriptions in parallel.
- [ ] **Downloadable PDF Audit Reports**: Export analysis summaries and rewrites into a formatted PDF.
- [ ] **Mobile-Optimized Responsive Views**: Enhancements for smaller tablet and smartphone viewports.
- [ ] **Production Deployment Manifests**: Dockerfile, docker-compose, and Nginx reverse-proxy setup.

---

## Troubleshooting

### 1. `No LLM provider available` Error
- **Cause**: Ollama is not running and `GEMINI_API_KEY` is not defined in `.env`.
- **Solution**: Either start Ollama with `ollama run llama3.1:8b` or obtain a free API key from [Google AI Studio](https://aistudio.google.com/) and place it in `.env`.

### 2. PDF Parsing Failures
- **Cause**: The PDF might be an image-only scan or corrupted.
- **Solution**: Ensure your resume contains selectable text. You can test by selecting and copying text directly in a standard PDF viewer.

### 3. File Size Exceeds 15MB
- **Cause**: Resumes with large uncompressed imagery.
- **Solution**: Compress the PDF or export a clean text-first version from Word/Google Docs.

---

## License

This project is licensed under the [MIT License](LICENSE).
