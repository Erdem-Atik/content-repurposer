import re
from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api._errors import (
    TranscriptsDisabled,
    NoTranscriptFound,
    CouldNotRetrieveTranscript,
    IpBlocked,
    RequestBlocked,
)

async def get_transcript(youtube_url: str) -> str:
    # Extract the 11-character video ID from various YouTube URL formats
    match = re.search(r"(?:v=|youtu\.be/)([a-zA-Z0-9_-]{11})", youtube_url)
    if not match:
        # Raise an error if the URL doesn't contain a valid video ID
        raise ValueError("Invalid YouTube URL")
    
    video_id = match.group(1)
    
    try:
        # Create an instance of the API and fetch the transcript for the video ID
        ytt_api = YouTubeTranscriptApi()
        fetched_transcript = ytt_api.fetch(video_id)
        
        # Join all transcript snippet text into a single string
        full_text = " ".join([snippet.text for snippet in fetched_transcript])
        return full_text
    except TranscriptsDisabled as exc:
        # The transcript feature is disabled for this video.
        raise RuntimeError(
            f"Transcript is disabled for YouTube video {video_id}."
        ) from exc
    except NoTranscriptFound as exc:
        # The video has no transcript available.
        raise RuntimeError(
            f"No transcript was found for YouTube video {video_id}."
        ) from exc
    except (IpBlocked, RequestBlocked, CouldNotRetrieveTranscript) as exc:
        # The request was blocked or the transcript could not be retrieved.
        raise RuntimeError(
            f"Transcript fetch failed for video {video_id}: {exc.__class__.__name__}."
        ) from exc
    except Exception as exc:
        # Catch any other unexpected error from the library.
        raise RuntimeError(
            f"Unexpected error fetching transcript for video {video_id}: {exc.__class__.__name__}: {exc}"
        ) from exc