"""Local faster-whisper transcription, compatible with the legacy JSON contract."""
import os
from functools import lru_cache

@lru_cache(maxsize=1)
def _model():
    from faster_whisper import WhisperModel
    return WhisperModel(os.getenv("REELS_WHISPER_MODEL", "medium"),
                        device=os.getenv("REELS_WHISPER_DEVICE", "cpu"),
                        compute_type=os.getenv("REELS_WHISPER_COMPUTE", "int8"))

def transcribe(path, lang=None, prompt=None):
    segments, info = _model().transcribe(str(path), language=None if lang in (None, "auto") else lang,
                                        initial_prompt=prompt or None, word_timestamps=True)
    words, spans = [], []
    for segment in segments:
        spans.append({"start": segment.start, "end": segment.end, "text": segment.text})
        for word in segment.words or []:
            if word.word.strip() and word.start is not None and word.end is not None:
                words.append({"word": word.word.strip(), "start": word.start, "end": word.end})
    return {"text": "".join(s["text"] for s in spans).strip(), "segments": spans,
            "words": words, "language": info.language, "duration": info.duration}
