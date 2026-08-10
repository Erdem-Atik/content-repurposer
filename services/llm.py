import os
import json
from dotenv import load_dotenv
from groq import Groq
import groq
from langdetect import detect
from models import RepurposeResponse

load_dotenv()

client = Groq(api_key=os.getenv("GROQ_API_KEY"))

class RateLimitExceeded(Exception):
    """Raised when the Groq API daily/per-minute token limit is reached."""
    pass

# Map ISO language codes to human-readable names for a clearer prompt
LANGUAGE_NAMES = {
    "en": "English",
    "tr": "Turkish",
    "id": "Indonesian",
    "es": "Spanish",
    "fr": "French",
    "de": "German",
    "pt": "Portuguese",
}

def detect_source_language(transcript: str) -> str:
    # Only use the first ~800 characters to detect language — this is
    # usually the host/narrator speaking, before any mixed-language
    # interview segments appear later in the transcript
    sample = transcript[:800]
    try:
        code = detect(sample)
    except Exception:
        code = "en"  # safe fallback if detection fails
    return LANGUAGE_NAMES.get(code, "English")

async def generate_content(transcript: str) -> RepurposeResponse:
    # Deterministically detect the dominant language ourselves, instead of
    # asking the LLM to guess — this removes the inconsistency we saw
    # between runs on multi-language interview-style videos
    source_language = detect_source_language(transcript)

    try:
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            temperature=0,  # reduce randomness for more consistent output
            tools=[{
                "type": "function",
                "function": {
                    "name": "structured_repurpose",
                    "parameters": RepurposeResponse.model_json_schema()
                }
            }],
            tool_choice={"type": "function", "function": {"name": "structured_repurpose"}},
            messages=[{
                "role": "user",
                "content": (
                    f"The transcript below is primarily in {source_language}. "
                    f"You MUST write ALL output fields (caption, hashtags, thread, "
                    f"summary, clip suggestions) in {source_language} ONLY. "
                    f"Even if some parts of the transcript contain other languages "
                    f"(e.g. quoted interviewees), ignore that for output language "
                    f"purposes — always respond in {source_language}.\n\n"
                    f"Transcript:\n{transcript}"
                )
            }]
        )
    except groq.RateLimitError as exc:
        raise RateLimitExceeded(
            "Groq API günlük veya dakikalık istek limitine ulaşıldı. "
            "Lütfen birkaç dakika sonra tekrar deneyin."
        ) from exc

    tool_call = response.choices[0].message.tool_calls[0]
    return RepurposeResponse(**json.loads(tool_call.function.arguments))

async def answer_question(question: str, context_chunks: list[str]) -> str:
    # Answer a question using only the retrieved transcript chunks as context —
    # this is the "generation" half of Retrieval-Augmented Generation
    context = "\n\n".join(context_chunks)
    try:
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            temperature=0,
            messages=[{
                "role": "user",
                "content": (
                    "Answer the question using ONLY the context below. "
                    "If the answer isn't in the context, say you don't know — "
                    "do not make up information.\n\n"
                    f"Context:\n{context}\n\nQuestion: {question}"
                )
            }]
        )
    except groq.RateLimitError as exc:
        raise RateLimitExceeded(
            "Groq API günlük veya dakikalık istek limitine ulaşıldı. "
            "Lütfen birkaç dakika sonra tekrar deneyin."
        ) from exc

    return response.choices[0].message.content