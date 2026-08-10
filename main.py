from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from models import RepurposeRequest, RepurposeResponse, AskRequest, AskResponse
from services.transcript import get_transcript, extract_video_id
from services.llm import generate_content, answer_question, RateLimitExceeded
from services.rag import index_transcript, retrieve_relevant_chunks
from database import init_db, save_repurpose_result, get_history

app = FastAPI()
app.mount("/static", StaticFiles(directory="static"), name="static")

@app.on_event("startup")
def on_startup():
    # Ensure the SQLite table exists before the app starts serving requests
    init_db()

@app.get("/")
def health():
    return {"status": "ok"}

@app.post("/repurpose", response_model=RepurposeResponse)
async def repurpose_content(req: RepurposeRequest):
    video_id = extract_video_id(req.youtube_url)

    try:
        transcript = await get_transcript(req.youtube_url)
    except Exception as e:
        raise HTTPException(400, f"Could not fetch transcript: {str(e)}")

    try:
        result = await generate_content(transcript)
    except RateLimitExceeded as e:
        raise HTTPException(429, str(e))
    except Exception as e:
        raise HTTPException(500, f"Content generation failed: {str(e)}")

    # Save this result to the database for history/audit purposes
    save_repurpose_result(video_id, req.youtube_url, result.model_dump())

    # Index the transcript into the vector store so /ask can query it later
    index_transcript(video_id, transcript)

    return result

@app.get("/history")
def history(limit: int = 20):
    # Return past repurpose results, most recent first
    return get_history(limit)

@app.post("/ask", response_model=AskResponse)
async def ask_question(req: AskRequest):
    # Normalize the input the same way /repurpose does, so users can paste
    # either the full URL or just the ID without needing to know the difference
    video_id = extract_video_id(req.youtube_url)

    chunks = retrieve_relevant_chunks(video_id, req.question)
    if not chunks:
        raise HTTPException(
            404,
            "No indexed transcript found for this video. Run /repurpose on it first."
        )
    try:
        answer = await answer_question(req.question, chunks)
    except RateLimitExceeded as e:
        raise HTTPException(429, str(e))
    return AskResponse(answer=answer, sources=chunks)