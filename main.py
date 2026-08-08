from fastapi import FastAPI, HTTPException
from models import RepurposeRequest, RepurposeResponse
from services.transcript import get_transcript
from services.llm import generate_content

app = FastAPI()

@app.get("/")
def health():
    return {"status": "ok"}

@app.post("/repurpose", response_model=RepurposeResponse)
async def repurpose_content(req: RepurposeRequest):
    try:
        transcript = await get_transcript(req.youtube_url)
    except Exception as e:
            raise HTTPException(400, f"Could not fetch transcript: {str(e)}")
    
    result = await generate_content(transcript)
    return result