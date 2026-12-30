
import os
import tempfile
from uuid import uuid4
from pathlib import Path

from fastapi import (
    APIRouter,
    File,
    Form,
    HTTPException,
    UploadFile,
)

from backend.ownership.repository_analyzer import analyze_repository
from backend.ownership.question_generator import generate_questions
from backend.ownership.answer_evaluator import evaluate_all_answers
from backend.ownership.voice_processor import transcribe_audio
from backend.ownership.ownership_report import generate_ownership_report


router = APIRouter(
    prefix="/ownership",
    tags=["Project Ownership Verification"],
)


# --------------------------------------------------
# TEMPORARY SESSION STORAGE
# --------------------------------------------------

ownership_sessions = {}


# --------------------------------------------------
# START OWNERSHIP VERIFICATION
# --------------------------------------------------

@router.post("/start")
async def start_ownership_verification(
    github_url: str = Form(""),
    project_zip: UploadFile = File(None),
    candidate_name: str = Form(""),
):
    """
    Start ownership verification using either:
    - Public GitHub repository URL
    - Uploaded ZIP project
    """

    if bool(github_url.strip()) == bool(project_zip):
        raise HTTPException(
            status_code=400,
            detail="Provide either a GitHub URL or a ZIP file, not both.",
        )

    temp_path = None

    try:

        if github_url.strip():

            project_analysis = analyze_repository(
                github_url=github_url.strip()
            )

        else:

            filename = Path(project_zip.filename or "").name

            if not filename.lower().endswith(".zip"):
                raise HTTPException(
                    status_code=400,
                    detail="Only ZIP project files are supported.",
                )

            zip_content = await project_zip.read()

            if not zip_content:
                raise HTTPException(
                    status_code=400,
                    detail="Uploaded ZIP file is empty.",
                )
                
            if len(zip_content) > 25 * 1024 * 1024:
                 raise HTTPException(
                 status_code=400,
                 detail="ZIP file exceeds the 25 MB limit.",
    )

            with tempfile.NamedTemporaryFile(
                suffix=".zip",
                delete=False
            ) as temp_file:

                temp_file.write(zip_content)
                temp_path = temp_file.name

            project_analysis = analyze_repository(
                zip_path=temp_path
            )

        questions = generate_questions(
            project_analysis=project_analysis,
            number_of_questions=5,
        )

        session_id = str(uuid4())

        ownership_sessions[session_id] = {
            "project_analysis": project_analysis,
            "questions": questions,
            "answers": [],
            "candidate_name": candidate_name.strip(),
            "evaluation_result": None,
            "ownership_report": None,
        }

        return {
            "success": True,
            "session_id": session_id,
            "project": project_analysis["metadata"],
            "project_summary": project_analysis["summary"],
            "total_questions": len(questions),
            "message": "Project ownership verification started.",
        }

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error),
        )

    finally:

        if temp_path and os.path.exists(temp_path):
            os.remove(temp_path)


# --------------------------------------------------
# GET QUESTION
# --------------------------------------------------

@router.get("/{session_id}/question")
async def get_ownership_question(
    session_id: str,
    question_index: int = 0,
):
    session = ownership_sessions.get(session_id)

    if not session:
        raise HTTPException(
            status_code=404,
            detail="Ownership verification session not found.",
        )

    questions = session["questions"]

    if question_index < 0 or question_index >= len(questions):
        raise HTTPException(
            status_code=404,
            detail="Question not found.",
        )

    return {
        "success": True,
        "question_index": question_index,
        "total_questions": len(questions),
        "question": questions[question_index],
    }


# --------------------------------------------------
# SUBMIT TEXT OR VOICE ANSWER
# --------------------------------------------------

@router.post("/{session_id}/answer")
async def submit_ownership_answer(
    session_id: str,
    question_id: int = Form(...),
    answer: str = Form(""),
    audio: UploadFile = File(None),
):
    session = ownership_sessions.get(session_id)

    if not session:
        raise HTTPException(
            status_code=404,
            detail="Ownership verification session not found.",
        )

    questions = session["questions"]

    selected_question = next(
        (
            question
            for question in questions
            if question["id"] == question_id
        ),
        None,
    )

    if not selected_question:
        raise HTTPException(
            status_code=404,
            detail="Question not found.",
        )

    existing_answer = next(
        (
            item
            for item in session["answers"]
            if item["question"]["id"] == question_id
        ),
        None,
    )

    if existing_answer:
        raise HTTPException(
            status_code=409,
            detail="An answer has already been submitted for this question.",
        )

    answer = answer.strip()
    answer_source = "text"

    if audio:

        audio_content = await audio.read()

        if not audio_content:
            raise HTTPException(
                status_code=400,
                detail="Audio recording is empty.",
            )

        if len(audio_content) > 20 * 1024 * 1024:
            raise HTTPException(
                status_code=400,
                detail="Audio exceeds the 20 MB limit.",
            )

        mime_type = (
            audio.content_type or "audio/wav"
        ).split(";")[0].strip().lower()

        try:
            transcription = transcribe_audio(
                audio_bytes=audio_content,
                mime_type=mime_type,
            )

            answer = transcription["transcript"]
            answer_source = "voice"

        except Exception as error:
            raise HTTPException(
                status_code=400,
                detail=f"Audio transcription failed: {error}",
            )

    if not answer:
        raise HTTPException(
            status_code=400,
            detail="Please provide a text or voice answer.",
        )

    session["answers"].append({
        "question": selected_question,
        "answer": answer,
        "answer_source": answer_source,
    })

    return {
        "success": True,
        "question_id": question_id,
        "answer_source": answer_source,
        "transcript": answer if answer_source == "voice" else None,
        "answered_questions": len(session["answers"]),
        "remaining_questions": len(questions) - len(session["answers"]),
        "message": "Answer submitted successfully.",
    }


# --------------------------------------------------
# EVALUATE ALL ANSWERS
# --------------------------------------------------

@router.post("/{session_id}/evaluate")
async def evaluate_ownership(session_id: str):

    session = ownership_sessions.get(session_id)

    if not session:
        raise HTTPException(
            status_code=404,
            detail="Ownership verification session not found.",
        )

    if session["evaluation_result"] is not None:
        raise HTTPException(
            status_code=409,
            detail="This session has already been evaluated.",
        )

    questions = session["questions"]
    answers = session["answers"]

    if len(answers) != len(questions):
        raise HTTPException(
            status_code=400,
            detail="Please answer all questions before evaluation.",
        )

    try:

        evaluation_input = [
            {
                "question": item["question"],
                "answer": item["answer"],
            }
            for item in answers
        ]

        evaluation_result = evaluate_all_answers(
            project_analysis=session["project_analysis"],
            answered_questions=evaluation_input,
        )

        ownership_report = generate_ownership_report(
            project_analysis=session["project_analysis"],
            evaluation_result=evaluation_result,
            candidate_name=session["candidate_name"] or None,
        )

        session["evaluation_result"] = evaluation_result
        session["ownership_report"] = ownership_report

        return {
            "success": True,
            "message": "Ownership assessment completed.",
            "ownership_summary": ownership_report[
                "ownership_assessment"
            ],
        }

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Ownership evaluation failed: {error}",
        )


# --------------------------------------------------
# GET OWNERSHIP RESULT
# --------------------------------------------------

@router.get("/{session_id}/result")
async def get_ownership_result(session_id: str):

    session = ownership_sessions.get(session_id)

    if not session:
        raise HTTPException(
            status_code=404,
            detail="Ownership verification session not found.",
        )

    if session["ownership_report"] is None:
        raise HTTPException(
            status_code=400,
            detail="Ownership assessment has not been completed.",
        )

    return {
        "success": True,
        "ownership_report": session["ownership_report"],
    }
