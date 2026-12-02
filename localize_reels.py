#!/usr/bin/env python3
"""Adapt a separate copy of the MIT reels-montage kit; no network calls."""
import ast
import pathlib
import sys

LOCAL = '''"""Local faster-whisper transcription, compatible with the legacy JSON contract."""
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
'''

def replace_function(src, name, replacement):
    nodes = [n for n in ast.parse(src).body if isinstance(n, ast.FunctionDef) and n.name == name]
    if len(nodes) != 1:
        raise ValueError("Expected exactly one function: " + name)
    n = nodes[0]
    lines = src.splitlines(keepends=True)
    return "".join(lines[:n.lineno-1]) + replacement.rstrip() + "\n" + "".join(lines[n.end_lineno:])

def main():
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python localize_reels.py <separate-copy-of-reels-montage>")
    root = pathlib.Path(sys.argv[1]).resolve()
    if root == (pathlib.Path.home() / ".claude" / "skills" / "reels-montage").resolve():
        raise SystemExit("Refusing to patch the standard working skill. Use a separate copy.")
    prep = root / "scripts/prep.py"
    ref = root / "scripts/reference/analyze_reference.py"
    req = root / "requirements.txt"
    p, r, q = [x.read_text(encoding="utf-8") for x in (prep, ref, req)]
    p = replace_function(p, "whisper", '''def whisper(mp3, lang, prompt=VOCAB):
    from local_whisper import transcribe
    return transcribe(mp3, lang, prompt)
''')
    p = p.replace("OPENAI_API_KEY (whisper-1, required for init/words), ", "")
    r = replace_function(r, "words_one", '''def words_one(p, d, lang, vocab):
    from local_whisper import transcribe
    w = f"{d}/work/{rid(p)}"
    if os.path.exists(f"{w}/words.json") or not os.path.exists(f"{w}/audio16.mp3"):
        return rid(p)
    data = transcribe(f"{w}/audio16.mp3", lang, vocab)
    with open(f"{w}/words.json", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)
    return rid(p)
''')
    old = '    if step in ("words", "vision", "listen", "all"): env_key("OPENAI_API_KEY")'
    if old not in r:
        raise SystemExit("Unexpected analyzer version; no files written.")
    r = r.replace(old, '''    if step in ("vision", "listen", "all"):
        raise SystemExit("Legacy paid API stage disabled. Run prep, words, agent-assisted frame tagging, report separately.")''')
    r = r.replace('with cf.ThreadPoolExecutor(8) as ex: print("words", list(ex.map(lambda p: words_one(p, d, lang, vocab), P)), flush=True)', 'print("words", [words_one(p, d, lang, vocab) for p in P], flush=True)')
    r = r.replace("OpenAI whisper-1 word timestamps", "local faster-whisper word timestamps")
    r = r.replace("OPENAI_API_KEY (required for words/vision/listen)", "legacy API stages vision/listen/all disabled in this edition")
    if "faster-whisper" not in q:
        q += "\n# Local workshop speech recognition\nfaster-whisper>=1.1,<2\nyt-dlp\nopencv-python-headless<5\n"
    for s in (p, r, LOCAL):
        ast.parse(s)
    for f, content in ((prep,p),(ref,r),(req,q),(root/"scripts/local_whisper.py",LOCAL)):
        f.write_text(content, encoding="utf-8")
    print("Patched local transcription and disabled legacy analyzer API stages. Install requirements and test separately.")

if __name__ == "__main__":
    main()
