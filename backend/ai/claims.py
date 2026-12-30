
import re


# ============================================================
# Helpers
# ============================================================

def normalize_space(value: str) -> str:
    """Normalize whitespace without changing meaningful characters."""
    return re.sub(r"\s+", " ", value or "").strip()


def contains_term(text: str, term: str) -> bool:
    """
    Match a term as a standalone technology or skill.

    Java       matches Java, but not JavaScript.
    SQL        matches SQL, but not SQLAlchemy.
    C++        matches C++.
    """
    text = text or ""
    term = normalize_space(term)

    if not text or not term:
        return False

    pattern = (
        r"(?<![A-Za-z0-9_+#.])"
        + re.escape(term)
        + r"(?![A-Za-z0-9_+#.])"
    )

    return re.search(pattern, text, re.IGNORECASE) is not None


def value_matches_skill(candidate_value, skill: str) -> bool:
    """Safely search strings and nested lists or dictionaries."""
    if candidate_value is None:
        return False

    if isinstance(candidate_value, dict):
        values = list(candidate_value.keys()) + list(
            candidate_value.values()
        )
        return any(value_matches_skill(value, skill) for value in values)

    if isinstance(candidate_value, (list, tuple, set)):
        return any(
            value_matches_skill(value, skill)
            for value in candidate_value
        )

    if isinstance(candidate_value, (str, int, float)):
        return contains_term(str(candidate_value), skill)

    return False


def _make_claim(
    claim: str,
    claim_type: str,
    **extra,
) -> dict:
    """Create a consistently structured detected claim."""
    result = {
        "claim": normalize_space(claim),
        "type": claim_type,
        "status": "detected",
        "evidence": {
            "resume": True,
            "github": False,
            "linkedin": False,
        },
    }
    result.update(extra)
    return result


def _deduplicate_claims(claims: list[dict]) -> list[dict]:
    """Deduplicate claims by type and normalized name."""
    unique = {}

    for claim in claims:
        if not isinstance(claim, dict):
            continue

        name = normalize_space(str(claim.get("claim", "")))
        claim_type = normalize_space(
            str(claim.get("type", ""))
        ).lower()

        if not name or not claim_type:
            continue

        key = (claim_type, name.casefold())

        if key not in unique:
            claim["claim"] = name
            claim.setdefault("status", "detected")
            claim.setdefault(
                "evidence",
                {
                    "resume": True,
                    "github": False,
                    "linkedin": False,
                },
            )
            unique[key] = claim

    return list(unique.values())


# ============================================================
# Skills
# ============================================================

SKILL_PATTERNS = [
    "Python",
    "Java",
    "JavaScript",
    "TypeScript",
    "React",
    "Node.js",
    "FastAPI",
    "Flask",
    "Django",
    "SQL",
    "MongoDB",
    "PostgreSQL",
    "Machine Learning",
    "Deep Learning",
    "Artificial Intelligence",
    "AI",
    "Data Science",
    "Data Analysis",
    "Git",
    "GitHub",
    "Docker",
    "AWS",
    "Google Cloud",
]


CANONICAL_SKILLS = {
    "ai": "Artificial Intelligence",
    "artificial intelligence": "Artificial Intelligence",
    "ml": "Machine Learning",
    "machine learning": "Machine Learning",
    "js": "JavaScript",
    "javascript": "JavaScript",
    "ts": "TypeScript",
    "typescript": "TypeScript",
    "postgres": "PostgreSQL",
    "postgresql": "PostgreSQL",
}


def canonicalize_skill(skill: str) -> str:
    normalized = normalize_space(skill)
    return CANONICAL_SKILLS.get(normalized.casefold(), normalized)


# ============================================================
# Education
# ============================================================

EDUCATION_PATTERNS = [
    r"\bB\.?\s*Tech\b",
    r"\bBachelor of Technology\b",
    r"\bM\.?\s*Tech\b",
    r"\bMaster of Technology\b",
    r"\bB\.?\s*Sc\b",
    r"\bM\.?\s*Sc\b",
    r"\bMBA\b",
    r"\bIntermediate\b",
    r"\b12th\b",
    r"\b10th\b",
]


# ============================================================
# Project Technologies
# ============================================================

PROJECT_TECHNOLOGIES = [
    "Python",
    "Java",
    "C++",
    "C",
    "JavaScript",
    "TypeScript",
    "React",
    "ReactJS",
    "Node.js",
    "NodeJS",
    "Express.js",
    "ExpressJS",
    "FastAPI",
    "Flask",
    "Django",
    "SQL",
    "MySQL",
    "PostgreSQL",
    "MongoDB",
    "Redis",
    "Docker",
    "AWS",
    "Google Cloud",
    "Artificial Intelligence",
    "AI",
    "Machine Learning",
    "Deep Learning",
    "Pandas",
    "NumPy",
    "Scikit-learn",
]


def extract_project_technologies(text: str) -> list[str]:
    found = []

    for technology in PROJECT_TECHNOLOGIES:
        if contains_term(text, technology):
            if technology not in found:
                found.append(technology)

    return found


# ============================================================
# Project Name Cleaning
# ============================================================

def clean_project_name(project_name: str) -> str:
    value = normalize_space(project_name)

    # Remove numbered-list prefixes such as "1. " or "2) ".
    # Do not strip numbers that are part of a project name.
    value = re.sub(
        r"^\s*\d+[.)]\s*",
        "",
        value,
    )

    value = re.sub(
        r"^[\-*•‣●▪◦]+\s*",
        "",
        value,
    )

    value = re.sub(
        r"^(?:project|projects|personal projects)\s*[:\-]?\s*",
        "",
        value,
        flags=re.IGNORECASE,
    )

    stop_patterns = [
        r"\bgithub link\b",
        r"\blinkedin\b",
        r"\btech stack\b",
        r"\bdescription\s*:",
        r"\bdeveloped\b",
        r"\bbuilt\b",
        r"\busing\b",
        r"\bbackend\s*:",
        r"\bfrontend\s*:",
    ]

    for pattern in stop_patterns:
        match = re.search(pattern, value, re.IGNORECASE)
        if match:
            value = value[:match.start()]
            break

    value = value.strip(" :-|.,;")

    if not value or len(value) > 80:
        return ""

    ignored = {
        "project",
        "projects",
        "personal projects",
        "experience",
        "work experience",
        "skills",
        "education",
    }

    if value.casefold() in ignored:
        return ""

    return value


# ============================================================
# Project Extraction
# ============================================================

def extract_project_claims(resume_text: str) -> list[dict]:
    original_text = resume_text or ""
    normalized_text = normalize_space(original_text)
    projects = []

    section_match = re.search(
        r"\b(?:personal\s+projects|projects)\b\s*[:\-]?\s*"
        r"(.*?)"
        r"(?=\b(?:work experience|experience|education|"
        r"certifications?|certificates?|credentials?|"
        r"technical skills|skills)\b|$)",
        normalized_text,
        re.IGNORECASE,
    )

    if section_match:
        section_text = section_match.group(1).strip()

        # Extract numbered project entries where possible.
        numbered_matches = re.findall(
            r"(?:^|\s)"
            r"\d+[.)]\s*"
            r"(.+?)"
            r"(?=\s+\d+[.)]\s+|$)",
            section_text,
            re.IGNORECASE,
        )

        for raw_project in numbered_matches:
            raw_project = raw_project.strip()
            project_name = clean_project_name(raw_project)

            if not project_name:
                continue

            projects.append(
                _make_claim(
                    project_name,
                    "project",
                    project_text=raw_project,
                    technologies=extract_project_technologies(
                        raw_project
                    ),
                )
            )

    # Also support explicit entries such as "Project: PlacementGPT".
    explicit_matches = re.findall(
        r"\b(?:project name|project)\s*[:\-]\s*"
        r"([A-Za-z0-9][A-Za-z0-9 _+#.\-]{2,80})",
        original_text,
        re.IGNORECASE,
    )

    for raw_project in explicit_matches:
        project_name = clean_project_name(raw_project)

        if not project_name:
            continue

        projects.append(
            _make_claim(
                project_name,
                "project",
                project_text=raw_project,
                technologies=extract_project_technologies(
                    raw_project
                ),
            )
        )

    return _deduplicate_claims(projects)


# ============================================================
# Certification Extraction
# ============================================================

_CERTIFICATION_HEADING = (
    r"(?:certifications?|certificates?|credentials?)"
)

_NEXT_SECTION_HEADING = (
    r"(?:personal\s+projects|projects|education|"
    r"work experience|experience|technical skills|skills)"
)


def extract_certification_claims(resume_text: str) -> list[dict]:
    text = resume_text or ""

    section_match = re.search(
        rf"(?im)^[ \t]*{_CERTIFICATION_HEADING}"
        rf"[ \t]*[:\-]?[ \t]*"
        rf"(.*?)"
        rf"(?=^[ \t]*{_NEXT_SECTION_HEADING}"
        rf"\b[ \t]*[:\-]?[ \t]*|\Z)",
        text,
        re.IGNORECASE | re.DOTALL | re.MULTILINE,
    )

    # Some extracted PDFs do not preserve headings on separate lines.
    if not section_match:
        section_match = re.search(
            rf"\b{_CERTIFICATION_HEADING}\b\s*[:\-]?\s*"
            rf"(.*?)"
            rf"(?=\b{_NEXT_SECTION_HEADING}\b|$)",
            text,
            re.IGNORECASE | re.DOTALL,
        )

    if not section_match:
        return []

    section_text = section_match.group(1).strip()

    # Split on the PDF DEL separator, common bullets, or newlines.
    entries = re.split(
        r"[\x7f•▪◦●‣]+|\r?\n+",
        section_text,
    )

    certifications = []

    for entry in entries:
        entry = normalize_space(entry)

        if not entry:
            continue

        # Preserve durations such as "5-Day Workshop" and "3-Day AI Workshop".
        # Only remove clear numbered-list markers, not digit-hyphen prefixes.
        entry = re.sub(
            r"^\s*\d+[.)]\s*",
            "",
            entry,
        )

        entry = re.sub(
            r"^[\-*•▪◦●‣]+\s*",
            "",
            entry,
        )

        # Remove credential IDs and links without deleting the certification name.
        entry = re.sub(
            r"\b(?:credential\s*)?id\s*[:#\-]?\s*\S+",
            "",
            entry,
            flags=re.IGNORECASE,
        )

        entry = re.sub(
            r"\b(?:credential\s*)?(?:url|link)\s*[:\-]?\s*\S+",
            "",
            entry,
            flags=re.IGNORECASE,
        )

        entry = normalize_space(entry).strip(" :-|,;")

        if not entry or len(entry) > 180:
            continue

        if entry.casefold() in {
            "certificate",
            "certificates",
            "certification",
            "certifications",
            "credentials",
        }:
            continue

        certifications.append(
            _make_claim(entry, "certification")
        )

    return _deduplicate_claims(certifications)


# ============================================================
# Main Claim Extraction
# ============================================================

def extract_claims(resume_text: str) -> list[dict]:
    text = resume_text or ""
    claims = []

    # Exclude skill matches that appear only within certification entries.
    certification_claims = extract_certification_claims(text)
    certification_text = " ".join(
        claim["claim"] for claim in certification_claims
    )

    # --------------------------------------------------------
    # Skills
    # --------------------------------------------------------

    for skill in SKILL_PATTERNS:
        if (
            contains_term(text, skill)
            and not contains_term(certification_text, skill)
        ):
            claims.append(
                _make_claim(
                    canonicalize_skill(skill),
                    "skill",
                )
            )

    # --------------------------------------------------------
    # Education
    # --------------------------------------------------------

    for pattern in EDUCATION_PATTERNS:
        match = re.search(pattern, text, re.IGNORECASE)

        if match:
            claims.append(
                _make_claim(match.group(0), "education")
            )

    # --------------------------------------------------------
    # Certifications
    # --------------------------------------------------------

    claims.extend(certification_claims)

    # --------------------------------------------------------
    # Projects
    # --------------------------------------------------------

    claims.extend(extract_project_claims(text))

    return _deduplicate_claims(claims)


# ============================================================
# GitHub Repository Helpers
# ============================================================

def get_repository_name(repository: dict) -> str:
    if not isinstance(repository, dict):
        return ""

    return normalize_space(
        str(
            repository.get(
                "name",
                repository.get("repository", ""),
            )
        )
    )


def get_repository_values(repository: dict) -> list[str]:
    """Collect technology-related values from a repository."""
    if not isinstance(repository, dict):
        return []

    values = []

    fields = [
        "technology",
        "technologies",
        "language",
        "languages",
        "topics",
        "skills",
    ]

    for field in fields:
        value = repository.get(field)

        if value is None:
            continue

        if isinstance(value, dict):
            values.extend(str(item) for item in value.keys())
            values.extend(
                str(item)
                for item in value.values()
                if isinstance(item, (str, int, float))
            )

        elif isinstance(value, (list, tuple, set)):
            values.extend(str(item) for item in value)

        else:
            values.append(str(value))

    return values


# ============================================================
# GitHub Claim Matching
# ============================================================

def match_github_claim(claim: str, github_evidence: dict) -> dict:
    """
    Match a claim against repository technology evidence.

    Does not infer a technology from a repository name alone.
    """
    result = {
        "verified": False,
        "repositories": [],
        "repository_matches": [],
        "technology_matches": [],
    }

    if not isinstance(github_evidence, dict):
        return result

    claim = canonicalize_skill(claim)

    if not claim:
        return result

    repositories = github_evidence.get("repositories", [])

    if isinstance(repositories, dict):
        repositories = list(repositories.values())

    if not isinstance(repositories, list):
        repositories = []

    for repository in repositories:
        if not isinstance(repository, dict):
            continue

        repository_name = get_repository_name(repository)
        matched_values = []

        # Check each supported evidence field separately.
        for field in (
            "technology",
            "technologies",
            "language",
            "languages",
            "topics",
            "skills",
        ):
            value = repository.get(field)

            if value is None:
                continue

            candidates = []

            if isinstance(value, dict):
                candidates.extend(value.keys())
                candidates.extend(
                    item
                    for item in value.values()
                    if isinstance(item, (str, int, float))
                )

            elif isinstance(value, (list, tuple, set)):
                candidates.extend(value)

            else:
                candidates.append(value)

            for candidate in candidates:
                candidate = str(candidate)

                if contains_term(candidate, claim):
                    if candidate not in matched_values:
                        matched_values.append(candidate)

        if matched_values:
            result["verified"] = True

            if (
                repository_name
                and repository_name not in result["repositories"]
            ):
                result["repositories"].append(repository_name)

            result["repository_matches"].append(
                {
                    "repository": repository_name,
                    "matched_evidence": matched_values,
                }
            )

            for value in matched_values:
                if value not in result["technology_matches"]:
                    result["technology_matches"].append(value)

    # Check global evidence only if it is explicitly supplied.
    for field in ("technology_evidence", "skill_evidence"):
        global_evidence = github_evidence.get(field, [])

        if isinstance(global_evidence, dict):
            candidates = list(global_evidence.keys())
            candidates.extend(
                value
                for value in global_evidence.values()
                if isinstance(value, (str, int, float))
            )

        elif isinstance(global_evidence, (list, tuple, set)):
            candidates = list(global_evidence)

        else:
            candidates = [global_evidence] if global_evidence else []

        for candidate in candidates:
            candidate = str(candidate)

            if contains_term(candidate, claim):
                result["verified"] = True

                if candidate not in result["technology_matches"]:
                    result["technology_matches"].append(candidate)

    return result
