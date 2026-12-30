
# ============================================================
# PersonaDNA - Trust Scoring Engine
# ============================================================


def clamp_score(score: float) -> int:
    """Keep trust score between 0 and 100."""
    return max(0, min(100, round(score)))


def safe_confidence(value) -> float:
    """Safely convert confidence to a 0-100 float."""
    try:
        return max(0.0, min(100.0, float(value or 0)))
    except (TypeError, ValueError):
        return 0.0


def calculate_trust_score(
    identity: dict,
    github_evidence: dict,
    claims: list[dict] | None = None,
    evidence_report: list[dict] | None = None,
    linkedin_evidence: dict | None = None,
) -> dict:

    identity = identity or {}
    github_evidence = github_evidence or {}
    linkedin_evidence = linkedin_evidence or {}

    claims = claims or []
    evidence_report = evidence_report or []

    breakdown = {}

    # ========================================================
    # 1. CLAIM EVIDENCE — 30 POINTS
    # ========================================================

    valid_report = [
        item for item in evidence_report
        if isinstance(item, dict)
    ]

    report_scores = []

    for item in valid_report:
        try:
            score = float(item.get("score", 0))
        except (TypeError, ValueError):
            score = 0.0

        report_scores.append(max(0.0, min(100.0, score)))

    claim_score = 0.0

    if report_scores:
        average_score = sum(report_scores) / len(report_scores)
        claim_score = (average_score / 100) * 30

    breakdown["claim_evidence"] = round(claim_score)

    # ========================================================
    # 2. RAG VERIFICATION — 20 POINTS
    # ========================================================

    rag_claims = [
        claim for claim in claims
        if isinstance(claim, dict) and claim.get("rag_status")
    ]

    verified_statuses = {
        "verified",
        "supported",
        "confirmed",
        "match",
        "matched",
        "strong",
        "true",
    }

    partial_statuses = {
        "partially_supported",
        "partially supported",
        "partial",
    }

    rag_points = 0.0
    confidence_values = []

    for claim in rag_claims:

        status = str(
            claim.get("rag_status", "")
        ).strip().lower()

        confidence = safe_confidence(
            claim.get("rag_confidence", 0)
        )

        if confidence > 0:
            confidence_values.append(confidence)

        if status in verified_statuses:
            points = confidence / 100

        elif status in partial_statuses:
            points = (confidence / 100) * 0.60

        else:
            points = 0.0

        rag_points += min(points, 1.0)

    rag_score = 0.0

    if rag_claims:
        rag_score = (
            rag_points / len(rag_claims)
        ) * 20

    breakdown["rag_verification"] = round(rag_score)

    ai_confidence = (
        round(sum(confidence_values) / len(confidence_values))
        if confidence_values
        else 0
    )

    # ========================================================
    # 3. IDENTITY VERIFICATION — 20 POINTS
    #
    # GitHub identity  = 10
    # LinkedIn identity = 10
    # ========================================================

    github_found = bool(
        github_evidence.get("profile_found", False)
    )

    github_match = bool(
        identity.get("github_match", False)
    )

    linkedin_authorized = bool(
        linkedin_evidence.get("authorized_source", False)
    )

    linkedin_match = bool(
        identity.get("linkedin_match", False)
    )

    identity_score = 0

    if github_found and github_match:
        identity_score += 10

    if linkedin_authorized and linkedin_match:
        identity_score += 10

    breakdown["identity_verification"] = identity_score

    # ========================================================
    # 4. GITHUB QUALITY — 15 POINTS
    #
    # Profile existence       = 4
    # Repository availability = 3
    # Repository metadata     = 4
    # Technology evidence     = 4
    # ========================================================

    repositories = github_evidence.get("repositories", [])
    technology_evidence = github_evidence.get(
        "technology_evidence", []
    )

    if not isinstance(repositories, list):
        repositories = []

    if not isinstance(technology_evidence, list):
        technology_evidence = []

    valid_repositories = [
        repo for repo in repositories
        if isinstance(repo, dict)
    ]

    github_score = 0

    if github_found and github_match:

        # Profile exists and identity matches.
        github_score += 4

        # Repository availability.
        if valid_repositories:
            github_score += 2

        if len(valid_repositories) >= 3:
            github_score += 1

        # Repository metadata quality.
        quality_repositories = 0
        technology_set = set()

        for repo in valid_repositories:

            language = repo.get("language")
            technologies = repo.get("technologies", [])
            topics = repo.get("topics", [])

            if not isinstance(technologies, list):
                technologies = []

            if not isinstance(topics, list):
                topics = []

            has_metadata = False

            if language:
                technology_set.add(str(language).strip().lower())
                has_metadata = True

            for technology in technologies:
                if technology:
                    technology_set.add(
                        str(technology).strip().lower()
                    )
                    has_metadata = True

            for topic in topics:
                if topic:
                    technology_set.add(str(topic).strip().lower())
                    has_metadata = True

            if has_metadata:
                quality_repositories += 1

        if valid_repositories:
            metadata_ratio = (
                quality_repositories / len(valid_repositories)
            )
            github_score += round(metadata_ratio * 4)

        # Technology evidence.
        if technology_evidence:
            github_score += min(4, len(technology_set) or 1)

    breakdown["github_quality"] = min(github_score, 15)

    # ========================================================
    # 5. LINKEDIN VERIFICATION — 15 POINTS
    #
    # Authorized source = 7
    # Identity match     = 8
    # ========================================================

    linkedin_score = 0

    if linkedin_authorized:
        linkedin_score += 7

        if linkedin_match:
            linkedin_score += 8

    breakdown["linkedin_verification"] = min(
        linkedin_score, 15
    )

    # ========================================================
    # 6. TOTAL TRUST SCORE
    # ========================================================

    trust_score = clamp_score(
        breakdown["claim_evidence"]
        + breakdown["rag_verification"]
        + breakdown["identity_verification"]
        + breakdown["github_quality"]
        + breakdown["linkedin_verification"]
    )

    breakdown["total"] = trust_score

    # ========================================================
    # 7. RISK LEVEL
    # ========================================================

    if trust_score >= 80:
        risk_level = "Low"

    elif trust_score >= 60:
        risk_level = "Medium"

    else:
        risk_level = "High"

    # ========================================================
    # 8. RECRUITER VERDICT
    # ========================================================

    if trust_score >= 90:

        recruiter_verdict = (
            "Excellent supporting evidence. "
            "The candidate's claims are strongly "
            "supported by the available evidence."
        )

    elif trust_score >= 80:

        recruiter_verdict = (
            "Strong supporting evidence. "
            "The candidate's profile is well "
            "supported by the available evidence."
        )

    elif trust_score >= 70:

        recruiter_verdict = (
            "Good supporting evidence. "
            "Minor manual verification is recommended."
        )

    elif trust_score >= 60:

        recruiter_verdict = (
            "Moderate supporting evidence. "
            "Manual verification is recommended."
        )

    else:

        recruiter_verdict = (
            "Limited supporting evidence. "
            "Additional verification is recommended."
        )

    # ========================================================
    # FINAL RESULT
    # ========================================================

    return {
        "trust_score": trust_score,
        "ai_confidence": ai_confidence,
        "risk_level": risk_level,
        "recruiter_verdict": recruiter_verdict,
        "score_breakdown": breakdown,
    }
