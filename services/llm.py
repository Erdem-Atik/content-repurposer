import os
from dotenv import load_dotenv
from groq import Groq
from models import RepurposeResponse

load_dotenv()

client = Groq(api_key=os.getenv("GROQ_API_KEY"))

async def generate_content(transcript: str) -> RepurposeResponse:
    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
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
                "Repurpose this transcript into multi-platform content.\n\n"
                "IMPORTANT: First detect the language of the transcript below. "
                "Then write ALL output fields (caption, hashtags, thread, summary, "
                "clip suggestions) in that exact same language. Do not translate "
                "to English unless the transcript itself is in English.\n\n"
                f"Transcript:\n{transcript}"
            )
        }]
    )

    tool_call = response.choices[0].message.tool_calls[0]
    import json
    return RepurposeResponse(**json.loads(tool_call.function.arguments))