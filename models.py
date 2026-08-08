from pydantic import BaseModel
from typing import List


class RepurposeRequest(BaseModel):
    youtube_url: str

class ClipSuggestion(BaseModel):
    timestamp: str
    reason: str

class RepurposeResponse(BaseModel):
    instagram_caption: str
    hashtags: List[str]
    twitter_thread: List[str]
    blog_summary: str
    clip_suggestions: List[ClipSuggestion]