
import os
from pathlib import Path

from dotenv import load_dotenv
from groq import Groq


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]
ENV_PATH = PROJECT_ROOT / ".env"

load_dotenv(dotenv_path=ENV_PATH, override=True)

MODEL_NAME = "whisper-large-v3"

MAX_AUDIO_SIZE = 20 * 1024 * 1024  # 20 MB

SUPPORTED_AUDIO_TYPES = {
    "audio/wav",
    "audio/x-wav",
    "audio/mpeg",
    "audio/mp3",
    "audio/aac",
    "audio/ogg",
    "audio/flac",
    "audio/aiff",
    "audio/mp4",
    "audio/webm",
}


# --------------------------------------------------
# GROQ CLIENT
# --------------------------------------------------

def get_groq_client():
    api_key = os.getenv("GROQ_API_KEY")

    if not api_key:
        raise ValueError(
            "GROQ_API_KEY not found. Check the root .env file."
        )

    return Groq(api_key=api_key)


# --------------------------------------------------
# AUDIO VALIDATION
# --------------------------------------------------

def validate_audio(audio_bytes, mime_type):

    if not audio_bytes:
        raise ValueError("Audio file is empty.")

    if not isinstance(audio_bytes, bytes):
        raise ValueError("Invalid audio data.")

    if len(audio_bytes) > MAX_AUDIO_SIZE:
        raise ValueError("Audio file exceeds the 20 MB size limit.")

    mime_type = mime_type.split(";")[0].strip().lower()

    if mime_type not in SUPPORTED_AUDIO_TYPES:
        raise ValueError(
            f"Unsupported audio format: {mime_type}"
        )

    return mime_type


# --------------------------------------------------
# AUDIO TRANSCRIPTION
# --------------------------------------------------

def transcribe_audio(audio_bytes, mime_type="audio/wav"):

    try:
        # Validate uploaded audio
        mime_type = validate_audio(audio_bytes, mime_type)

        # Initialize Groq client
        client = get_groq_client()

        # Map MIME types to file extensions
        extension_map = {
            "audio/wav": "wav",
            "audio/x-wav": "wav",
            "audio/mpeg": "mp3",
            "audio/mp3": "mp3",
            "audio/aac": "aac",
            "audio/ogg": "ogg",
            "audio/flac": "flac",
            "audio/aiff": "aiff",
            "audio/mp4": "mp4",
            "audio/webm": "webm",
        }

        filename = f"recording.{extension_map.get(mime_type, 'wav')}"

        # Transcribe audio using Groq Whisper
        response = client.audio.transcriptions.create(
            file=(filename, audio_bytes, mime_type),
            model=MODEL_NAME,
            response_format="json",
            temperature=0.0,
        )

        transcript = response.text.strip()

        if not transcript:
            raise ValueError(
                "No understandable speech detected in the audio."
            )

        return {
            "success": True,
            "transcript": transcript,
            "source": "voice",
        }

    except Exception as error:
        raise RuntimeError(
            f"Voice transcription failed: {str(error)}"
        ) from error


# --------------------------------------------------
# TRANSCRIBE AUDIO FILE
# --------------------------------------------------

def transcribe_audio_file(file_path, mime_type="audio/wav"):

    file_path = Path(file_path)

    if not file_path.exists():
        raise FileNotFoundError(
            f"Audio file not found: {file_path}"
        )

    if not file_path.is_file():
        raise ValueError("Provided path is not a file.")

    if file_path.stat().st_size > MAX_AUDIO_SIZE:
        raise ValueError("Audio file exceeds the 20 MB size limit.")

    try:
        with open(file_path, "rb") as audio_file:
            audio_bytes = audio_file.read()

        return transcribe_audio(
            audio_bytes=audio_bytes,
            mime_type=mime_type,
        )

    except Exception as error:
        raise RuntimeError(
            f"Audio file transcription failed: {str(error)}"
        ) from error
