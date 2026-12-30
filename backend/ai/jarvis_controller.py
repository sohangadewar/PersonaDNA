
import os
from pathlib import Path

import speech_recognition as sr
import pyttsx3
from dotenv import load_dotenv
from google import genai


# ============================================================
# ENVIRONMENT CONFIGURATION
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]
ENV_PATH = PROJECT_ROOT / ".env"

load_dotenv(dotenv_path=ENV_PATH, override=True)

print("ENV file found:", ENV_PATH.exists())
print(
    "Gemini API key loaded:",
    bool(os.getenv("GEMINI_API_KEY"))
)


# ============================================================
# TEXT-TO-SPEECH
# ============================================================

def speak(text: str):
    print(f"\nJarvis: {text}")

    engine = None

    try:
        speech_text = str(text).replace(
            "PersonaDNA",
            "Persona D N A"
        )

        engine = pyttsx3.init("sapi5")
        engine.setProperty("rate", 165)
        engine.setProperty("volume", 1.0)

        engine.say(speech_text)
        engine.runAndWait()

    except Exception as error:
        print(f"TTS Error: {repr(error)}")

    finally:
        if engine:
            try:
                engine.stop()
            except Exception as error:
                print(f"TTS Stop Error: {repr(error)}")


# ============================================================
# SPEECH RECOGNITION
# ============================================================

recognizer = sr.Recognizer()


def listen():
    """Listen to microphone and convert speech into text."""

    try:
        with sr.Microphone() as source:

            print("\nListening...")

            recognizer.adjust_for_ambient_noise(
                source,
                duration=0.5
            )

            try:
                audio = recognizer.listen(
                    source,
                    timeout=5,
                    phrase_time_limit=10
                )

            except sr.WaitTimeoutError:
                print("No speech detected.")
                return ""

    except OSError as error:
        print(f"Microphone Error: {error}")
        speak("I cannot access the microphone.")
        return ""

    try:
        print("Processing speech...")

        command = recognizer.recognize_google(audio)

        print(f"You: {command}")

        return command.lower().strip()

    except sr.UnknownValueError:
        print("Sorry, I could not understand that.")
        speak("Sorry, I could not understand what you said.")
        return ""

    except sr.RequestError as error:
        print(f"Speech recognition service error: {error}")
        speak(
            "I am unable to connect to the speech recognition service."
        )
        return ""


# ============================================================
# GEMINI AI RESPONSE
# ============================================================

def get_ai_response(question, analysis_result):

    try:
        api_key = os.getenv("GEMINI_API_KEY")

        print(
            "Gemini key visible to Jarvis:",
            bool(api_key)
        )

        if not api_key:
            print("GEMINI_API_KEY is missing.")
            return "My AI response service is not configured."

        client = genai.Client(api_key=api_key)

        prompt = f"""
You are Jarvis, the AI assistant inside PersonaDNA.

You were developed by Sohan Gadewar as part of the PersonaDNA project.

Your role is to help recruiters understand candidate
verification, trust scores, skills, projects, and risks.

Candidate analysis data:
{analysis_result}

User question:
{question}

Instructions:

1. Answer clearly and naturally.
2. Use candidate analysis data whenever relevant.
3. Do not invent candidate information.
4. If the answer is not available in the candidate data,
   explain that clearly.
5. You can answer general questions about PersonaDNA,
   your purpose, and your development.
6. Keep answers concise and suitable for voice output.
"""

        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt
        )

        if response.text:
            return response.text.strip()

        return "I couldn't generate a response."

    except Exception as error:
        print(f"AI Response Error: {repr(error)}")
        return "Sorry, I couldn't process that question."


# ============================================================
# PROCESS JARVIS COMMANDS
# ============================================================

def process_jarvis_command(command, analysis_result):

    command = command.lower().strip()

    # ========================================================
    # VOICE SHUTDOWN
    # ========================================================

    shutdown_phrases = [
        "bye jarvis",
        "goodbye jarvis",
        "stop jarvis",
        "shutdown jarvis",
        "shut down jarvis",
        "exit jarvis",
        "exit",
        "quit",
        "goodbye",
        "shut down",
        "stop"
    ]

    if any(phrase in command for phrase in shutdown_phrases):
        return "__EXIT__"

    # ========================================================
    # WHO BUILT JARVIS
    # ========================================================

    if any(phrase in command for phrase in [
        "who built you",
        "who created you",
        "who developed you",
        "who made you"
    ]):

        return (
            "I was built by Sohan Gadewar "
            "as part of the PersonaDNA project."
        )

    # ========================================================
    # INTRODUCTION
    # ========================================================

    if (
        "introduce yourself" in command
        or "who are you" in command
        or "what are you" in command
        or "tell me about yourself" in command
    ):

        return (
            "I am Jarvis, the AI recruiting assistant "
            "of PersonaDNA. I analyze candidate evidence "
            "from resumes, GitHub, and LinkedIn, and help "
            "recruiters understand candidate trust, skills, "
            "risks, and verification."
        )

    # ========================================================
    # PURPOSE
    # ========================================================

    if (
        "your purpose" in command
        or "what is your purpose" in command
        or "what is the purpose" in command
        or "what do you do" in command
        or "purpose of personadna" in command
    ):

        return (
            "My purpose is to help recruiters verify "
            "candidate claims using real evidence. "
            "I analyze resumes, GitHub, and LinkedIn "
            "information and provide evidence-based "
            "insights about candidate skills, trust, "
            "risk, and verification."
        )

    # ========================================================
    # TRUST SCORE
    # ========================================================

    if (
        "trust score" in command
        or "trust level" in command
        or "how trustworthy" in command
    ):

        return (
            f"The candidate trust score is "
            f"{analysis_result.get('trust_score', 0)}."
        )

    # ========================================================
    # AI CONFIDENCE
    # ========================================================

    if (
        "ai confidence" in command
        or "confidence score" in command
        or "confidence" in command
    ):

        return (
            f"The AI confidence is "
            f"{analysis_result.get('ai_confidence', 0)} percent."
        )

    # ========================================================
    # VERIFIED CLAIMS
    # ========================================================

    if (
        "verified claims" in command
        or "verified claim" in command
        or "how many claims" in command
        or "how many verified" in command
    ):

        return (
            f"There are "
            f"{analysis_result.get('verified_claims', 0)} "
            f"verified claims."
        )

    # ========================================================
    # RISK
    # ========================================================

    if (
        "risk level" in command
        or "candidate risk" in command
        or command == "risk"
        or "what is the risk" in command
    ):

        return (
            f"The current risk level is "
            f"{analysis_result.get('risk_level', 'unknown')}."
        )

    # ========================================================
    # RECRUITER VERDICT
    # ========================================================

    if (
        "recruiter verdict" in command
        or "candidate verdict" in command
        or "verdict" in command
        or "should i hire" in command
    ):

        return (
            f"The recruiter verdict is "
            f"{analysis_result.get('recruiter_verdict', 'unknown')}."
        )

    # ========================================================
    # CANDIDATE SKILLS
    # ========================================================

    if (
        "candidate skills" in command
        or "what skills" in command
        or "skills" in command
        or "technical skills" in command
    ):

        skills = analysis_result.get("skills", [])

        if not skills:
            return "No candidate skills are currently available."

        return (
            "The candidate skills are "
            + ", ".join(str(skill) for skill in skills)
            + "."
        )

    # ========================================================
    # CANDIDATE PROJECTS
    # ========================================================

    if (
        "projects" in command
        or "candidate projects" in command
        or "what projects" in command
        or "what project" in command
    ):

        projects = analysis_result.get("projects", [])

        if not projects:
            return (
                "I do not have project information "
                "available in the current analysis."
            )

        return (
            "The candidate has the following projects: "
            + ", ".join(str(project) for project in projects)
            + "."
        )

    # ========================================================
    # CANDIDATE OVERVIEW
    # ========================================================

    if (
        "tell me about the candidate" in command
        or "about the candidate" in command
        or "candidate overview" in command
        or "give me an overview of the candidate" in command
    ):

        trust_score = analysis_result.get("trust_score", 0)
        ai_confidence = analysis_result.get("ai_confidence", 0)
        verified_claims = analysis_result.get("verified_claims", 0)
        risk_level = analysis_result.get("risk_level", "unknown")
        recruiter_verdict = analysis_result.get(
            "recruiter_verdict",
            "unknown"
        )

        return (
            f"The candidate has a trust score of "
            f"{trust_score}, with an AI confidence of "
            f"{ai_confidence} percent and "
            f"{verified_claims} verified claims. "
            f"The current risk level is {risk_level}. "
            f"The recruiter verdict is {recruiter_verdict}."
        )

    # ========================================================
    # HELP
    # ========================================================

    if (
        "help" in command
        or "what can you do" in command
        or "commands" in command
    ):

        return (
            "You can ask me about my identity, purpose, "
            "candidate trust score, AI confidence, verified "
            "claims, risk level, recruiter verdict, "
            "candidate skills, or projects. "
            "You can say Bye Jarvis to shut me down."
        )

    # ========================================================
    # UNKNOWN COMMAND - GEMINI FALLBACK
    # ========================================================

    return get_ai_response(command, analysis_result)


# ============================================================
# START JARVIS
# ============================================================

def start_jarvis(analysis_result=None):

    # ========================================================
    # TEMPORARY TEST DATA
    # ========================================================

    if analysis_result is None:

        analysis_result = {
            "trust_score": 74,
            "ai_confidence": 78,
            "verified_claims": 6,
            "risk_level": "Medium",

            "recruiter_verdict": (
                "Consider for Technical Interview "
                "after further verification"
            ),

            "skills": [
                "Python",
                "Java",
                "JavaScript",
                "React",
                "HTML",
                "CSS",
                "FastAPI",
                "Flask",
                "REST",
                "SQL",
                "PostgreSQL",
                "Artificial Intelligence",
                "Machine Learning",
                "Data Science",
                "Git",
                "GitHub",
                "Google Cloud",
                "RAG",
                "LangChain"
            ],

            "projects": [
                "PersonaDNA",
                "Smart Attendance System",
                "PlacementGPT",
                "Jarvis AI Desktop Assistant"
            ]
        }

    # ========================================================
    # STARTUP MESSAGE
    # ========================================================

    print("\n" + "=" * 60)
    print("PERSONADNA JARVIS")
    print("=" * 60)

    speak(
        "Hello. I am Jarvis, "
        "the PersonaDNA AI recruiting assistant."
    )

    speak(
        "I am ready to answer questions about the candidate."
    )

    # ========================================================
    # MAIN LOOP
    # ========================================================

    while True:

        command = listen()

        if not command:
            continue

        response = process_jarvis_command(
            command,
            analysis_result
        )

        if response == "__EXIT__":

            speak(
                "Goodbye. "
                "PersonaDNA verification session ended."
            )

            break

        speak(response)


# ============================================================
# RUN DIRECTLY
# ============================================================

if __name__ == "__main__":

    start_jarvis()
