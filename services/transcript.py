import re
from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api._errors import (
    TranscriptsDisabled,
    NoTranscriptFound,
    CouldNotRetrieveTranscript,
    IpBlocked,
    RequestBlocked,
)

def extract_video_id(youtube_url: str) -> str:
    # Extract the 11-character video ID — now reusable outside this file too
    match = re.search(r"(?:v=|youtu\.be/)([a-zA-Z0-9_-]{11})", youtube_url)
    if not match:
        raise ValueError("Invalid YouTube URL")
    return match.group(1)


async def get_transcript(youtube_url: str) -> str:
    video_id = extract_video_id(youtube_url)


    try:
        ytt_api = YouTubeTranscriptApi()

        transcript_list = ytt_api.list(video_id)
        available_languages = [t.language_code for t in transcript_list]

        if not available_languages:
            raise RuntimeError(f"No transcripts listed for video {video_id}.")

        transcript = None

        # Step 1: try to find an English transcript specifically — generated
        # first, then manually created — before considering any other language
        if "en" in available_languages:
            try:
                transcript = transcript_list.find_generated_transcript(["en"])
            except Exception:
                try:
                    transcript = transcript_list.find_manually_created_transcript(["en"])
                except Exception:
                    transcript = None

        # Step 2: only if no English transcript exists in either form,
        # fall back to whatever generated transcript is available
        if transcript is None:
            try:
                transcript = transcript_list.find_generated_transcript(
                    available_languages
                )
            except Exception:
                transcript = transcript_list.find_manually_created_transcript(
                    available_languages
                )

        fetched_transcript = transcript.fetch()
        full_text = " ".join([snippet.text for snippet in fetched_transcript])
        print(f"[DEBUG] Selected language: {transcript.language_code}, first 200 chars: {full_text[:200]}")
        return full_text

    except TranscriptsDisabled as exc:
        raise RuntimeError(
            f"Transcript is disabled for YouTube video {video_id}."
        ) from exc
    except NoTranscriptFound as exc:
        raise RuntimeError(
            f"No transcript was found for YouTube video {video_id}."
        ) from exc
    except (IpBlocked, RequestBlocked, CouldNotRetrieveTranscript) as exc:
        raise RuntimeError(
            f"Transcript fetch failed for video {video_id}: {exc.__class__.__name__}."
        ) from exc
    except Exception as exc:
        raise RuntimeError(
            f"Unexpected error fetching transcript for video {video_id}: {exc.__class__.__name__}: {exc}"
        ) from exc