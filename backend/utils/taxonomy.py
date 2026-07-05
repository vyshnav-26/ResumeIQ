# Industry skill taxonomy for fallback keyword matching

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
