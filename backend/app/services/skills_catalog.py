"""Canonical skills taxonomy, aliases, role profiles, mini-projects, and learning resources."""
from __future__ import annotations

import re
from typing import Dict, List, Set, Tuple

# canonical_name -> (category, aliases)
SKILL_CATALOG: Dict[str, Tuple[str, List[str]]] = {
    # Programming languages
    "Python": ("technical", ["python", "python3", "py"]),
    "JavaScript": ("technical", ["javascript", "js", "ecmascript", "es6"]),
    "TypeScript": ("technical", ["typescript", "ts"]),
    "Java": ("technical", ["java", "core java", "java 17", "java 11"]),
    "C++": ("technical", ["c++", "cpp"]),
    "C": ("technical", ["c language", "ansi c"]),
    "C#": ("technical", ["c#", "csharp", "c-sharp"]),
    "Go": ("technical", ["golang", "go lang"]),
    "Rust": ("technical", ["rust"]),
    "Kotlin": ("technical", ["kotlin"]),
    "Swift": ("technical", ["swift"]),
    "PHP": ("technical", ["php"]),
    "Ruby": ("technical", ["ruby"]),
    "R": ("technical", ["r language", "r programming", "rstudio"]),
    "SQL": ("technical", ["sql", "t-sql", "pl/sql", "structured query language"]),
    "HTML": ("technical", ["html", "html5"]),
    "CSS": ("technical", ["css", "css3", "scss", "sass"]),
    "Bash": ("tool", ["bash", "shell scripting", "shell script"]),

    # Frontend frameworks & libraries
    "React": ("technical", ["react", "react.js", "reactjs"]),
    "Next.js": ("technical", ["next.js", "nextjs"]),
    "Vue.js": ("technical", ["vue", "vue.js", "vuejs"]),
    "Angular": ("technical", ["angular", "angularjs"]),
    "Tailwind CSS": ("technical", ["tailwind", "tailwind css", "tailwindcss"]),
    "Redux": ("technical", ["redux", "redux toolkit"]),
    "Bootstrap": ("technical", ["bootstrap"]),
    "Vite": ("tool", ["vite"]),
    "Figma": ("tool", ["figma"]),

    # Backend & APIs
    "FastAPI": ("technical", ["fastapi"]),
    "Django": ("technical", ["django", "drf", "django rest framework"]),
    "Flask": ("technical", ["flask"]),
    "Node.js": ("technical", ["node.js", "nodejs", "node js"]),
    "Express.js": ("technical", ["express", "express.js", "expressjs"]),
    "Spring Boot": ("technical", ["spring boot", "springboot", "spring framework"]),
    "GraphQL": ("technical", ["graphql"]),
    "REST APIs": ("technical", ["rest api", "rest apis", "restful api", "restful apis", "restful"]),
    "WebSockets": ("technical", ["websocket", "websockets"]),
    "Microservices": ("technical", ["microservices", "microservice architecture"]),
    "gRPC": ("technical", ["grpc"]),
    "JWT": ("technical", ["jwt", "json web token", "json web tokens"]),
    "OAuth": ("technical", ["oauth", "oauth2", "oauth 2.0"]),

    # Databases & Storage
    "PostgreSQL": ("technical", ["postgresql", "postgres", "psql"]),
    "MySQL": ("technical", ["mysql"]),
    "MongoDB": ("technical", ["mongodb", "mongo"]),
    "Redis": ("technical", ["redis"]),
    "SQLite": ("technical", ["sqlite", "sqlite3"]),
    "Firebase": ("tool", ["firebase", "firestore"]),
    "Supabase": ("tool", ["supabase"]),
    "Elasticsearch": ("technical", ["elasticsearch"]),
    "SQLAlchemy": ("technical", ["sqlalchemy"]),
    "Prisma": ("technical", ["prisma"]),
    "Hibernate": ("technical", ["hibernate", "jpa"]),

    # Data, Analytics & AI/ML
    "Pandas": ("technical", ["pandas"]),
    "NumPy": ("technical", ["numpy"]),
    "Scikit-learn": ("technical", ["scikit-learn", "sklearn", "scikit learn"]),
    "TensorFlow": ("technical", ["tensorflow", "tf"]),
    "PyTorch": ("technical", ["pytorch"]),
    "Keras": ("technical", ["keras"]),
    "NLP": ("technical", ["nlp", "natural language processing"]),
    "Computer Vision": ("technical", ["computer vision", "opencv"]),
    "Machine Learning": ("technical", ["machine learning", "ml"]),
    "Deep Learning": ("technical", ["deep learning", "neural networks"]),
    "LLMs": ("technical", ["llm", "llms", "large language models", "generative ai", "genai"]),
    "RAG": ("technical", ["rag", "retrieval augmented generation"]),
    "Prompt Engineering": ("technical", ["prompt engineering"]),
    "Matplotlib": ("technical", ["matplotlib"]),
    "Seaborn": ("technical", ["seaborn"]),
    "Power BI": ("tool", ["power bi", "powerbi"]),
    "Tableau": ("tool", ["tableau"]),
    "Excel": ("tool", ["excel", "microsoft excel", "ms excel", "pivot tables"]),
    "Apache Spark": ("technical", ["spark", "pyspark", "apache spark"]),
    "Airflow": ("tool", ["airflow", "apache airflow"]),
    "Statistics": ("technical", ["statistics", "statistical analysis", "hypothesis testing"]),
    "Data Analysis": ("technical", ["data analysis", "eda", "exploratory data analysis"]),
    "ETL": ("technical", ["etl", "data pipeline", "data pipelines"]),

    # Cloud, DevOps & Testing
    "Docker": ("tool", ["docker", "containerization", "containers"]),
    "Kubernetes": ("tool", ["kubernetes", "k8s"]),
    "AWS": ("tool", ["aws", "amazon web services", "ec2", "s3", "lambda"]),
    "Azure": ("tool", ["azure", "microsoft azure"]),
    "GCP": ("tool", ["gcp", "google cloud", "google cloud platform"]),
    "Git": ("tool", ["git"]),
    "GitHub": ("tool", ["github"]),
    "CI/CD": ("tool", ["ci/cd", "cicd", "github actions", "jenkins", "gitlab ci"]),
    "Linux": ("tool", ["linux", "ubuntu", "unix"]),
    "Nginx": ("tool", ["nginx"]),
    "Terraform": ("tool", ["terraform"]),
    "Pytest": ("tool", ["pytest"]),
    "Jest": ("tool", ["jest"]),
    "Unit Testing": ("technical", ["unit testing", "unit tests", "automated testing", "tdd"]),
    "Postman": ("tool", ["postman"]),
    "Swagger": ("tool", ["swagger", "openapi"]),

    # Core CS & Foundations
    "Data Structures & Algorithms": ("technical", ["data structures", "algorithms", "dsa", "data structures and algorithms"]),
    "OOP": ("technical", ["oop", "object-oriented programming", "object oriented programming"]),
    "DBMS": ("technical", ["dbms", "database management"]),
    "Operating Systems": ("technical", ["operating systems", "os concepts"]),
    "Computer Networks": ("technical", ["computer networks", "networking", "tcp/ip", "http"]),
    "System Design": ("technical", ["system design", "low-level design", "high-level design", "lld", "hld"]),
    "Agile": ("soft", ["agile", "scrum", "kanban"]),

    # Soft skills
    "Communication": ("soft", ["communication", "written communication", "verbal communication", "presentation"]),
    "Teamwork": ("soft", ["teamwork", "collaboration", "team player", "cross-functional"]),
    "Problem Solving": ("soft", ["problem solving", "problem-solving", "analytical thinking"]),
    "Leadership": ("soft", ["leadership", "mentoring", "mentorship"]),
    "Time Management": ("soft", ["time management", "prioritization"]),
    "Adaptability": ("soft", ["adaptability", "fast learner", "quick learner"]),
}

# Build reverse lookup for fast matching
ALIAS_TO_CANONICAL: Dict[str, str] = {}
for _canon, (_cat, _aliases) in SKILL_CATALOG.items():
    ALIAS_TO_CANONICAL[_canon.lower()] = _canon
    for _a in _aliases:
        ALIAS_TO_CANONICAL[_a.lower()] = _canon

# Related skill clusters for partial matches
SKILL_CLUSTERS: List[Set[str]] = [
    {"FastAPI", "Django", "Flask", "Node.js", "Express.js", "Spring Boot"},
    {"React", "Next.js", "Vue.js", "Angular"},
    {"PostgreSQL", "MySQL", "SQLite", "SQL"},
    {"AWS", "Azure", "GCP"},
    {"PyTorch", "TensorFlow", "Keras", "Scikit-learn"},
    {"Power BI", "Tableau", "Excel", "Matplotlib", "Seaborn"},
    {"Docker", "Kubernetes"},
    {"Pytest", "Jest", "Unit Testing"},
    {"Git", "GitHub", "CI/CD"},
    {"Machine Learning", "Deep Learning", "NLP", "Computer Vision", "Data Analysis"},
    {"LLMs", "RAG", "Prompt Engineering", "NLP"},
    {"JavaScript", "TypeScript"},
]

ROLE_PROFILES: Dict[str, Dict] = {
    "Software Engineer": {
        "core": ["Data Structures & Algorithms", "Python", "Java", "Git", "SQL", "REST APIs", "OOP"],
        "bonus": ["Docker", "CI/CD", "System Design", "Unit Testing", "PostgreSQL"],
        "level_hint": "Fresher / Entry-level",
    },
    "Backend Developer": {
        "core": ["Python", "FastAPI", "SQL", "PostgreSQL", "REST APIs", "Git", "Authentication", "JWT"],
        "bonus": ["Docker", "Redis", "Microservices", "Pytest", "AWS"],
        "level_hint": "Fresher / Junior",
    },
    "Frontend Developer": {
        "core": ["HTML", "CSS", "JavaScript", "TypeScript", "React", "Git", "REST APIs"],
        "bonus": ["Next.js", "Tailwind CSS", "Redux", "Jest", "Figma"],
        "level_hint": "Fresher / Junior",
    },
    "Full Stack Developer": {
        "core": ["JavaScript", "TypeScript", "React", "Node.js", "Python", "SQL", "REST APIs", "Git"],
        "bonus": ["PostgreSQL", "MongoDB", "Docker", "Tailwind CSS", "FastAPI", "Next.js"],
        "level_hint": "Fresher / Junior",
    },
    "Data Analyst": {
        "core": ["SQL", "Python", "Pandas", "Excel", "Data Analysis", "Statistics"],
        "bonus": ["Power BI", "Tableau", "Matplotlib", "Seaborn", "ETL"],
        "level_hint": "Fresher / Entry-level",
    },
    "AI / ML Engineer": {
        "core": ["Python", "NumPy", "Pandas", "Scikit-learn", "Machine Learning", "SQL", "Git"],
        "bonus": ["PyTorch", "TensorFlow", "NLP", "LLMs", "RAG", "Docker", "FastAPI"],
        "level_hint": "Fresher / Junior",
    },
    "DevOps / Cloud Engineer": {
        "core": ["Linux", "Git", "Docker", "CI/CD", "Bash", "Computer Networks"],
        "bonus": ["AWS", "Azure", "GCP", "Kubernetes", "Terraform", "Nginx"],
        "level_hint": "Junior",
    },
    "QA / Automation Engineer": {
        "core": ["Python", "Unit Testing", "Postman", "SQL", "Git", "REST APIs"],
        "bonus": ["Pytest", "Jest", "CI/CD", "JavaScript", "Agile"],
        "level_hint": "Fresher / Junior",
    },
}

LEARNING_RESOURCES: Dict[str, Dict] = {
    "Python": {
        "topics": ["Data structures & comprehensions", "OOP & modules", "File/JSON handling & async basics", "Error handling & typing"],
        "mini_project": "Build a CLI/API expense analyzer that parses CSV bank statements, categorizes spending, and generates a summary report.",
        "certifications": ["PCAP: Certified Associate in Python Programming", "CS50's Introduction to Programming with Python (free audit)"],
        "resources": [
            {"title": "Official Python Tutorial", "url": "https://docs.python.org/3/tutorial/", "type": "Docs"},
            {"title": "roadmap.sh — Python", "url": "https://roadmap.sh/python", "type": "Roadmap"},
        ],
    },
    "SQL": {
        "topics": ["JOINs, GROUP BY & HAVING", "Subqueries & CTEs", "Window functions", "Indexes & query plans"],
        "mini_project": "Load a public e-commerce dataset into PostgreSQL/SQLite and write 15 analytical queries answering retention, cohort, and revenue questions.",
        "certifications": ["SQL (Intermediate) — HackerRank", "Meta Database Engineer (audit)"],
        "resources": [
            {"title": "SQLBolt Interactive Lessons", "url": "https://sqlbolt.com/", "type": "Interactive"},
            {"title": "PostgreSQL Documentation", "url": "https://www.postgresql.org/docs/current/tutorial.html", "type": "Docs"},
        ],
    },
    "PostgreSQL": {
        "topics": ["Schema normalization & foreign keys", "Indexes (B-tree, GIN)", "Transactions & ACID", "EXPLAIN ANALYZE"],
        "mini_project": "Design a normalized job-application tracker schema with migrations, composite indexes, and query-plan benchmarks.",
        "certifications": ["PostgreSQL Fundamentals (free docs labs)"],
        "resources": [
            {"title": "PostgreSQL Official Tutorial", "url": "https://www.postgresql.org/docs/current/tutorial.html", "type": "Docs"},
            {"title": "Use The Index, Luke", "url": "https://use-the-index-luke.com/", "type": "Guide"},
        ],
    },
    "FastAPI": {
        "topics": ["Path/query params & Pydantic models", "Dependency injection", "JWT auth & middleware", "Testing with TestClient"],
        "mini_project": "Ship a small REST API with JWT login, CRUD endpoints, SQLite persistence, and 10+ pytest integration tests.",
        "certifications": ["No paid cert required — deploy a live repo with OpenAPI docs"],
        "resources": [
            {"title": "FastAPI Official Tutorial", "url": "https://fastapi.tiangolo.com/tutorial/", "type": "Docs"},
        ],
    },
    "React": {
        "topics": ["Components, props & hooks", "State & data fetching", "Forms & validation", "Routing & accessible UI"],
        "mini_project": "Build a filterable job-application board with search, status updates, form validation, and local/API persistence.",
        "certifications": ["Meta Front-End Developer (optional)"],
        "resources": [
            {"title": "React Official Docs (Learn)", "url": "https://react.dev/learn", "type": "Docs"},
            {"title": "roadmap.sh — React", "url": "https://roadmap.sh/react", "type": "Roadmap"},
        ],
    },
    "TypeScript": {
        "topics": ["Types, interfaces & unions", "Generics & utility types", "Typing API responses", "Strict mode best practices"],
        "mini_project": "Convert an existing JavaScript React app to strict TypeScript with typed API clients and zero `any` types.",
        "certifications": ["No paid cert required — portfolio repo preferred"],
        "resources": [
            {"title": "TypeScript Handbook", "url": "https://www.typescriptlang.org/docs/handbook/intro.html", "type": "Docs"},
        ],
    },
    "Docker": {
        "topics": ["Dockerfile & multi-stage builds", "Images, volumes & networks", "docker-compose for app+DB", "Environment variables & secrets"],
        "mini_project": "Containerize a FastAPI + PostgreSQL app with docker-compose, healthchecks, and a one-command README startup.",
        "certifications": ["Docker Foundations Professional Certificate (optional)"],
        "resources": [
            {"title": "Docker Official Getting Started", "url": "https://docs.docker.com/get-started/", "type": "Docs"},
        ],
    },
    "AWS": {
        "topics": ["IAM least privilege", "EC2 / Lambda basics", "S3 object storage", "RDS & environment configs"],
        "mini_project": "Deploy a static React frontend and a containerized API (or free-tier equivalent) with documented architecture diagram.",
        "certifications": ["AWS Certified Cloud Practitioner"],
        "resources": [
            {"title": "AWS Skill Builder (Free Tier)", "url": "https://skillbuilder.aws/", "type": "Course"},
        ],
    },
    "Git": {
        "topics": ["Branching & pull requests", "Rebase vs merge", "Conflict resolution", "Clean commit hygiene"],
        "mini_project": "Maintain a repo using feature branches, PR descriptions, issue templates, and a GitHub Actions test workflow.",
        "certifications": ["GitHub Foundations (optional)"],
        "resources": [
            {"title": "Pro Git Book (Free)", "url": "https://git-scm.com/book/en/v2", "type": "Book"},
        ],
    },
    "CI/CD": {
        "topics": ["GitHub Actions workflows", "Automated linting & testing", "Build artifacts", "Secrets management"],
        "mini_project": "Add a GitHub Actions workflow that runs pytest, TypeScript typecheck, and Vite production build on every pull request.",
        "certifications": ["GitHub Actions learning path"],
        "resources": [
            {"title": "GitHub Actions Quickstart", "url": "https://docs.github.com/en/actions/quickstart", "type": "Docs"},
        ],
    },
    "Machine Learning": {
        "topics": ["Train/test split & leakage", "Feature engineering", "Classification & regression metrics", "Cross-validation"],
        "mini_project": "Train and compare 3 models on a real tabular dataset, explain errors with a confusion matrix, and serve predictions via FastAPI.",
        "certifications": ["Machine Learning Specialization (audit)"],
        "resources": [
            {"title": "Scikit-learn User Guide", "url": "https://scikit-learn.org/stable/user_guide.html", "type": "Docs"},
            {"title": "Google ML Crash Course", "url": "https://developers.google.com/machine-learning/crash-course", "type": "Course"},
        ],
    },
    "Data Structures & Algorithms": {
        "topics": ["Arrays, hash maps & strings", "Trees, graphs & BFS/DFS", "Binary search & two pointers", "Time/space complexity analysis"],
        "mini_project": "Document 40 core problems in a GitHub repo with your own brute-force vs optimal explanations and complexity notes.",
        "certifications": ["Practice consistency beats certificates for DSA"],
        "resources": [
            {"title": "roadmap.sh — Computer Science", "url": "https://roadmap.sh/computer-science", "type": "Roadmap"},
        ],
    },
    "System Design": {
        "topics": ["Scalability, caching & queues", "Database indexing & sharding", "Rate limiting & reliability", "API contracts"],
        "mini_project": "Write a 2-page design doc for a URL shortener or notification service covering schema, APIs, bottlenecks, and trade-offs.",
        "certifications": ["No paid cert required"],
        "resources": [
            {"title": "System Design Primer (GitHub)", "url": "https://github.com/donnemartin/system-design-primer", "type": "Guide"},
        ],
    },
    "REST APIs": {
        "topics": ["HTTP methods & status codes", "Pagination, filtering & validation", "Auth headers & error payloads", "OpenAPI documentation"],
        "mini_project": "Build and document a versioned REST API with consistent error responses, pagination, and a Postman collection.",
        "certifications": ["Postman API Fundamentals Student Expert (free)"],
        "resources": [
            {"title": "MDN HTTP Guide", "url": "https://developer.mozilla.org/en-US/docs/Web/HTTP", "type": "Docs"},
        ],
    },
    "Unit Testing": {
        "topics": ["Arrange-Act-Assert pattern", "Fixtures & mocking", "Edge cases & negative tests", "Integration vs unit scope"],
        "mini_project": "Add unit and API integration tests reaching 80%+ coverage on one of your existing GitHub projects.",
        "certifications": ["No paid cert required"],
        "resources": [
            {"title": "Pytest Official Docs", "url": "https://docs.pytest.org/en/stable/", "type": "Docs"},
        ],
    },
    "Pytest": {
        "topics": ["Fixtures & parametrize", "Monkeypatching & mocking", "FastAPI TestClient", "Coverage reports"],
        "mini_project": "Write a pytest suite covering auth, validation errors, and happy paths for a Python web API.",
        "certifications": ["No paid cert required"],
        "resources": [
            {"title": "Pytest Getting Started", "url": "https://docs.pytest.org/en/stable/getting-started.html", "type": "Docs"},
        ],
    },
    "Redis": {
        "topics": ["Key-value & TTL caching", "Rate limiting patterns", "Pub/Sub basics", "Cache invalidation"],
        "mini_project": "Add response caching and simple rate limiting to a REST API and measure before/after latency.",
        "certifications": ["Redis University (free)"],
        "resources": [
            {"title": "Redis Documentation", "url": "https://redis.io/docs/latest/", "type": "Docs"},
        ],
    },
    "Pandas": {
        "topics": ["Data cleaning & missing values", "GroupBy & pivot tables", "Merging & joins", "Time-series basics"],
        "mini_project": "Clean a messy public CSV dataset, document assumptions, and export charts and insights into a reproducible notebook.",
        "certifications": ["Kaggle Pandas Course (free)"],
        "resources": [
            {"title": "Pandas User Guide", "url": "https://pandas.pydata.org/docs/user_guide/index.html", "type": "Docs"},
        ],
    },
    "Power BI": {
        "topics": ["Power Query data cleaning", "Star schema modeling", "DAX measures", "Interactive storytelling"],
        "mini_project": "Create a 2-page sales or placement analytics dashboard with clear KPIs, slicers, and written executive takeaways.",
        "certifications": ["Microsoft PL-300 (Power BI Data Analyst)"],
        "resources": [
            {"title": "Microsoft Learn — Power BI", "url": "https://learn.microsoft.com/en-us/training/powerplatform/power-bi", "type": "Course"},
        ],
    },
    "LLMs": {
        "topics": ["Structured JSON outputs", "Prompt injection hygiene", "Evaluation & hallucination checks", "Latency & cost limits"],
        "mini_project": "Build a small document Q&A tool that cites exact source lines and refuses to answer when evidence is missing.",
        "certifications": ["DeepLearning.AI short courses (free)"],
        "resources": [
            {"title": "Prompt Engineering Guide", "url": "https://www.promptingguide.ai/", "type": "Guide"},
        ],
    },
}


def extract_skills_from_text(text: str) -> List[Dict[str, str]]:
    """Extract canonical skills found in free text using word-boundary aware matching."""
    if not text:
        return []
    low = text.lower()
    found: Dict[str, str] = {}

    for alias, canon in sorted(ALIAS_TO_CANONICAL.items(), key=lambda x: len(x[0]), reverse=True):
        # Special care for very short tokens like 'c', 'r', 'go', 'ts', 'js'
        if alias in {"c", "r", "go", "js", "ts", "py", "tf", "ml"}:
            if alias == "c":
                pattern = r"(?<![a-zA-Z0-9+#])C(?![a-zA-Z0-9+#])"
                if re.search(pattern, text):
                    found[canon] = SKILL_CATALOG[canon][0]
                continue
            if alias == "r":
                pattern = r"(?<![a-zA-Z0-9])R(?=\s*[,/|;:\)\.]|\s+(?:programming|language|studio|shiny))"
                if re.search(pattern, text):
                    found[canon] = SKILL_CATALOG[canon][0]
                continue
            if alias == "go":
                pattern = r"(?<![a-zA-Z0-9])Go(?:lang)?(?![a-zA-Z0-9])"
                if re.search(pattern, text):
                    found[canon] = SKILL_CATALOG[canon][0]
                continue
            pattern = rf"(?<![a-zA-Z0-9+#]){re.escape(alias)}(?![a-zA-Z0-9+#])"
            if re.search(pattern, low):
                found[canon] = SKILL_CATALOG[canon][0]
            continue

        pattern = rf"(?<![a-zA-Z0-9+#]){re.escape(alias)}(?![a-zA-Z0-9+#])"
        if re.search(pattern, low):
            found[canon] = SKILL_CATALOG[canon][0]

    # Sort deterministically
    return [{"name": k, "category": v} for k, v in sorted(found.items(), key=lambda x: x[0])]


def normalize_skill(name: str) -> str:
    if not name:
        return ""
    cleaned = name.strip()
    return ALIAS_TO_CANONICAL.get(cleaned.lower(), cleaned)


def get_related_skills(skill: str) -> Set[str]:
    canon = normalize_skill(skill)
    related: Set[str] = set()
    for cluster in SKILL_CLUSTERS:
        if canon in cluster:
            related.update(cluster - {canon})
    return related


def get_learning_pack(skill: str) -> Dict:
    canon = normalize_skill(skill)
    if canon in LEARNING_RESOURCES:
        return {"skill": canon, **LEARNING_RESOURCES[canon]}
    return {
        "skill": canon,
        "topics": [
            f"Core fundamentals and vocabulary of {canon}",
            f"Standard patterns and common pitfalls in {canon}",
            f"Testing, debugging, and documentation with {canon}",
        ],
        "mini_project": f"Build a small, deployable weekend project using {canon} with a clear README, tests, and screenshots so it becomes proven resume evidence.",
        "certifications": [f"Verify if an industry-recognized {canon} certification is valued for your target role; a live GitHub repo often counts more for freshers."],
        "resources": [
            {"title": f"roadmap.sh — Developer Roadmaps", "url": "https://roadmap.sh/", "type": "Roadmap"},
            {"title": f"MDN / Official {canon} Docs (search)", "url": f"https://duckduckgo.com/?q={canon.replace(' ', '+')}+official+documentation", "type": "Docs"},
        ],
    }

