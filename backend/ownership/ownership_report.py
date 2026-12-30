
from datetime import datetime, timezone


# --------------------------------------------------
# SCORE CLASSIFICATION
# --------------------------------------------------

def classify_ownership_score(score: float):

    if score >= 90:
        return "Excellent", "Strong ownership understanding demonstrated."

    if score >= 75:
        return "Strong", "Good technical understanding demonstrated."

    if score >= 60:
        return "Moderate", "Moderate technical understanding demonstrated."

    if score >= 40:
        return "Limited", "Some technical understanding demonstrated."

    return (
        "Insufficient Evidence",
        "The candidate did not sufficiently demonstrate "
        "understanding during this assessment."
    )


# --------------------------------------------------
# CATEGORY SCORES
# --------------------------------------------------

def calculate_category_scores(evaluations: list):
    """
    Calculate scores across the ownership assessment categories.
    """

    weights = {
        "implementation": 25,
        "reasoning": 20,
        "architecture": 20,
        "debugging": 20,
        "design_decision": 15
    }

    category_scores = {
        category: []
        for category in weights
    }

    for item in evaluations:

        question_type = item.get("question_type", "")

        evaluation = item.get("evaluation", {})
        score = evaluation.get("score")

        if (
            question_type in category_scores
            and isinstance(score, (int, float))
        ):
            category_scores[question_type].append(score)

    result = {}

    for category, scores in category_scores.items():

        if scores:
            average = round(sum(scores) / len(scores), 2)
        else:
            average = None

        result[category] = {
            "weight": weights[category],
            "score": average,
            "questions_evaluated": len(scores)
        }

    return result


# --------------------------------------------------
# COLLECT STRENGTHS AND GAPS
# --------------------------------------------------

def collect_feedback(evaluations: list):

    strengths = []
    gaps = []

    for item in evaluations:

        evaluation = item.get("evaluation", {})

        strengths.extend(
            evaluation.get("strengths", [])
        )

        gaps.extend(
            evaluation.get("gaps", [])
        )

    return {
        "strengths": list(dict.fromkeys(strengths)),
        "gaps": list(dict.fromkeys(gaps))
    }


# --------------------------------------------------
# GENERATE OWNERSHIP REPORT
# --------------------------------------------------

def generate_ownership_report(
    project_analysis: dict,
    evaluation_result: dict,
    candidate_name: str = None
):
    """
    Build a structured project ownership assessment report.

    This report measures demonstrated technical understanding.
    It does not independently prove authorship or plagiarism.
    """

    if not isinstance(project_analysis, dict):
        raise ValueError("Invalid project analysis.")

    if not isinstance(evaluation_result, dict):
        raise ValueError("Invalid evaluation result.")

    evaluations = evaluation_result.get("evaluations", [])

    if not evaluations:
        raise ValueError("No evaluated answers found.")

    total_questions = len(evaluations)

    scores = []

    for item in evaluations:

        evaluation = item.get("evaluation", {})
        score = evaluation.get("score")

        if not isinstance(score, (int, float)):
            raise ValueError("An evaluation contains an invalid score.")

        if not 0 <= score <= 100:
            raise ValueError("An evaluation score is out of range.")

        scores.append(score)

    overall_score = round(sum(scores) / len(scores), 2)

    understanding_level, summary = classify_ownership_score(
        overall_score
    )

    category_scores = calculate_category_scores(
        evaluations
    )

    feedback = collect_feedback(evaluations)

    project_summary = project_analysis.get("summary", {})
    metadata = project_analysis.get("metadata", {})

    report = {
        "assessment_type": "Project Ownership Verification",

        "candidate_name": candidate_name,

        "project": {
            "name": metadata.get(
                "repository",
                "Uploaded Project"
            ),
            "source": metadata.get("source"),
            "total_files_analyzed": project_summary.get(
                "total_files", 0
            ),
            "languages_detected": project_summary.get(
                "languages", {}
            )
        },

        "ownership_assessment": {
            "ownership_score": overall_score,
            "understanding_level": understanding_level,
            "summary": summary,
            "total_questions": total_questions,
            "category_scores": category_scores
        },

        "technical_feedback": feedback,

        "question_evaluations": evaluations,

        "assessment_interpretation": (
            "This score represents the candidate's demonstrated "
            "understanding of the submitted project during this "
            "assessment. It is not conclusive proof of authorship, "
            "originality, or plagiarism."
        ),

        "assessment_timestamp": datetime.now(
            timezone.utc
        ).isoformat()
    }

    return report


# --------------------------------------------------
# EXPORT REPORT AS DICTIONARY
# --------------------------------------------------

def get_ownership_summary(report: dict):

    if not isinstance(report, dict):
        raise ValueError("Invalid ownership report.")

    assessment = report.get("ownership_assessment", {})

    return {
        "ownership_score": assessment.get("ownership_score"),
        "understanding_level": assessment.get("understanding_level"),
        "summary": assessment.get("summary"),
        "total_questions": assessment.get("total_questions"),
        "project_name": report.get("project", {}).get("name")
    }
