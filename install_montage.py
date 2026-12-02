#!/usr/bin/env python3
"""Install the workshop skill into a new local Codex workspace."""
import argparse, os, pathlib, shutil, subprocess, sys, venv
p = argparse.ArgumentParser()
p.add_argument("workspace")
p.add_argument("--skip-model", action="store_true")
p.add_argument("--selftest", action="store_true")
a = p.parse_args()
src = pathlib.Path(__file__).resolve().parent / "montage-kit"
dst = pathlib.Path(a.workspace).expanduser().resolve()
if dst.exists():
    raise SystemExit("Choose a new workspace; existing directories are never overwritten.")
if sys.version_info < (3, 10):
    raise SystemExit("Python 3.10+ required (3.11 recommended).")
for x in ("node", "npm", "npx", "ffmpeg", "ffprobe"):
    if not shutil.which(x):
        raise SystemExit(f"Missing {x}. Install the system dependency and retry.")
node = subprocess.check_output(["node","--version"], text=True).strip()
if int(node.lstrip("v").split(".")[0]) < 22:
    raise SystemExit("Node.js 22+ required.")
skill = dst / ".agents/skills/reels-montage"
shutil.copytree(src, skill)
(dst/"AGENTS.md").write_text("""# Montage workshop
Use .agents/skills/reels-montage/SKILL.md. Open this workspace in Codex.
All Python commands use the workspace .venv Python, or the skill automatically re-enters it.
Keep personal media and style profiles local; never use paid APIs or change the engine for one reel.
Use the current Codex session to inspect frames, do not call separate model APIs.
""", encoding="utf-8")
(dst/".gitignore").write_text("*\n", encoding="utf-8")
v = dst / ".venv"
venv.EnvBuilder(with_pip=True).create(v)
py = v / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
env = dict(os.environ, PYTHONUTF8="1", REELS_VENV=str(v), REELS_NO_VENV="1")
def run(args):
    subprocess.run([str(x) for x in args], check=True, env=env)
run([py,"-m","pip","install","-r",skill/"requirements.txt"])
run([shutil.which("npx.cmd") if os.name == "nt" else shutil.which("npx"),"--yes","hyperframes@0.8.78","--version"])
if not a.skip_model:
    run([py,"-c","from faster_whisper import WhisperModel; WhisperModel('medium', device='cpu', compute_type='int8'); print('Whisper Medium ready')"])
if a.selftest:
    run([py,skill/"scripts/selftest.py","--out",dst/"selftest"])
print(f"Workspace: {dst}. Open it in Codex. {'Self-test passed.' if a.selftest else 'Full render not tested; run selftest.py before using.'}")
