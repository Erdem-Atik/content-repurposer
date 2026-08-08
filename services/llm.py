import os
from dotenv import load_dotenv
from groq import Groq
from models import RepurposeResponse

# Load environment variables from .env file
load_dotenv()

# Initialize the Groq client using the API key from environment
client = Groq(api_key=os.getenv("GROQ_API_KEY"))

async def generate_content(transcript: str) -> RepurposeResponse:
    # Call the Groq API with a tool definition matching our response schema
    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        # Define the tool in OpenAI-compatible function format
        tools=[{
            "type": "function",
            "function": {
                "name": "structured_repurpose",
                "parameters": RepurposeResponse.model_json_schema()
            }
        }],
        # Force the model to always call this specific tool
        tool_choice={"type": "function", "function": {"name": "structured_repurpose"}},
        messages=[{
            "role": "user",
            "content": f"Repurpose this transcript into multi-platform content:\n\n{transcript}"
        }]
    )

    # Extract the tool call arguments from the response
    tool_call = response.choices[0].message.tool_calls[0]
    
    # Parse the JSON arguments string into our Pydantic model for validation
    import json
    return RepurposeResponse(**json.loads(tool_call.function.arguments))