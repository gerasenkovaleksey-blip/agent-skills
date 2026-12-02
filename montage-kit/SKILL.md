---
name: reels-montage
description: Local-first talking-head video editing with HyperFrames; analyze 5–10 reference videos in Codex and create a separate montage style skill, then edit a take in that style.
---

# Reels montage — Codex workshop

Original MIT engine by Igor Kosolapov; workshop adaptation. No separate paid API keys. All model-assisted visual analysis and editing decisions use the current Codex session; transcription and render are local. Do not use legacy API stages or paid voice/SFX calls. Never upload raw media or private style profiles to GitHub. Work in separate local project directories.

## A. Create a style

1. Ask for 5–10 permitted reference URLs or local MP4s, language and style name. Use `scripts/reference/fetch_reels.py <profile> <inputs...> --no-apify` from the skill directory. Failed URLs: ask for local video. Do not read browser cookies without consent.
2. Run `scripts/reference/analyze_reference.py <profile> prep`, then `... words --lang ru` (choose actual language); use workspace Python. Medium is default. The prepared frames are sampled at 2 fps.
3. Inspect actual frames with Codex in batches. For each reel write `work/<id>/vision.json` as {"frames":[...]}: each frame contains all SCHEMA fields from analyze_reference.py and numeric t = zero-based frame index / 2. Read the actual frames, never invent tags. If audio cannot be heard, mark subjective audio attributes unverified. Optionally run local stems if Demucs is installed. Do not call vision/listen/all legacy stages.
4. Run `... report`. Read STYLE_METRICS.md, style.json and reference instructions; build beat sheets and finish style-bible.md. Show the measured traits and design rules; get user approval. Then run `scripts/reference/make_skill.py <profile> --name montage-<slug> --dest <workspace>/.agents/skills`. Restart Codex session for discovery. Use paths quoted on Windows and Mac. Do not use paths from another machine.
5. For editing, choose the profile, show a timecoded beat plan before building, await approval; preserve versions, render draft and check visual and audio QA. Never claim a test or render succeeded unless it did.

## B. Edit a take

**1. Prepare the take**
```bash
python3 $S/prep.py init <raw.mov> $P --lang en --vocab "ProductName, OtherName" [--script script.txt]
```
Normalizes to 1080×1920 @30, gets word timings from whisper and writes `work/phrases.txt`. Read the phrases: find retakes, slips,
dead parts. `--vocab` teaches whisper product names; `--script` lays the known script over whisper's timings (restores spelling
and punctuation). The sound offset of phone MOVs is fixed automatically.
```bash
python3 $S/prep.py cut $P --drop 12.4-15.1,40.2-41.0
```
Cuts every pause longer than 0.18 s and the marked ranges → `work/clean.mp4` and a numbered `work/words.txt`. The word number is
`w:N` in the plan. **A take full of repeated attempts:** keep only the good ranges with `cut $P --keep 0.8-9.1,11.5-20.6,...`,
then re-transcribe the clean cut with `prep.py words $P --script script.txt` (whisper glues repeats together, so raw timings lie).
```bash
python3 $S/prep.py voice $P --chain
python3 $S/prep.py face $P
python3 $S/prep.py cutout $P
```
Voice clean-up (local EQ/compression chain), face track
(`work/face.json`), person cutout (`work/clean_subject.webm`). `prep.py all <raw> $P --lang en` runs everything.

**2. Assets** go to `$P/assets/`: logos, 3D emoji, GitHub cards and site screenshots come from `fetch_assets.py` (examples in
`shot-library.md`). The product needs real screenshots and screen recordings. A real person named in the script appears only on a
real photo you may use. Build every visual fresh for this reel.

**3. Plan**
```bash
python3 $S/autoplan.py $P --cta KEYWORD --lang en --style <profile folder> [--accent "#D97757"] [--era 2025]
```
Gives `plan.draft.json`: beats cut at phrases, layouts alternating like the style, `TODO` placeholders instead of graphics. Without
`--style` it uses the user's only profile, or stops and asks. Read the profile's `style-bible.md`, `beat-planning.md` and `shot-library.md`, replace every `TODO` with a concrete graphic, move beat borders and
layouts where needed, and save as `plan.json`.

**4. Lint the plan**
```bash
python3 $S/plan_lint.py $P [--projects projects]
```
Zero errors required. Resolve the warnings about layout shares, long static beats, two faces in a row and a late first change.
With `--projects` (or `$REELS_PROJECTS`) it also fails a plan whose opening repeats one of the user's two latest reels.

**5. Build and contact sheet** (gate)
```bash
python3 $S/build.py $P
(cd $P/hf && npx -y hyperframes@0.8.78 lint .)
python3 $S/snap.py $P
```
Lint must show 0 errors (`nested_structure_needs_subcomposition` warnings are expected and harmless). `snap.py` writes one still
per beat to `work/snap_sheet.jpg`. Look at it with Read and check: every beat shows what is being said; no empty zones; captions
readable and off the eyes; the head sits right in the arch with nothing floating above the hair. Fix the plan and rebuild: a
snapshot takes seconds, a render takes minutes.

**6. Render**
```bash
PRODUCER_BROWSER_GPU_MODE=hardware npx -y hyperframes@0.8.78 render $P/hf -o $P/out/picture.mp4 --fps 30 --quality looks
```
About 2–3 minutes per 30–60 s of reel on a recent Mac; run it in the background. Drop the GPU variable off macOS. If Chrome
exits at once (a sandboxed agent shell on macOS blocks it), run the render with the sandbox off or ask the user to run the
command in their terminal; `npx -y hyperframes@0.8.78 doctor` shows what is missing.

**7. Sound and delivery** (details: `references/sound-design.md`)
```bash
python3 $S/finish.py $P $P/out/picture.mp4 --name <slug>
```
The engine places sounds from the graphic events: the opening swell (or the user's own riser in `open_riser/` of their kit), a whoosh on every scene change by transition type, pops,
clicks, typing, counter rolls that lock with a click, up to three hero moments (riser, music dip, impact, sparkle). Variants
rotate, pitch and level vary slightly, the music gives up only the voice band, buried key cues are raised until they cut
through. Profile `bold` (default) keeps every cue clearly audible; `measured` reproduces the style's quiet measured levels. Output:
`out/<slug>.mp4` at −14 LUFS and a light copy `out/<slug>_light.mp4` under 20 MB.

**8. Compare with the style** (gate)
```bash
python3 $S/qa.py $P
```
Compares pace, pauses, first change, layout shares, effect density and loudness with the style's targets and writes
`out/qa_sheet.jpg` (one frame per second). Look at it. Fix failures in the plan, not in the output.

## Craft rules that hold in any style

The numbers come from the user's style profile; these hold whatever it says:
1. **Speech from the first frame**; something moves on screen from frame one; the first picture change within about 3 s.
2. **Cuts on clause starts**, 20–60 ms before the word (`t0: "w:N"`).
3. **The layout changes on every cut**, in the style's shares; never two faces in a row.
4. **Everything said is drawn.** A brand → its logo, early. A number → a counter. A verb → a UI state change. A claim → proof: a
   screenshot, README or post. A person → their real photo you may use.
5. **Nothing stands still longer than 2 s.** Inside a long beat something changes every 0.3–0.6 s.
6. **One accent colour per reel**: only benefits, numbers, highlights and the CTA keyword get it.
7. **Captions** in the style's chunk size; no caption where the word is already drawn.
8. **Sound is half the edit**: an opening sound, a soft transition and a whoosh on every scene change, effects audible in profile
   `bold`, music under the whole reel.
9. **Every reel new, the style the same**: keep the grid, captions, accent discipline and sound system; change the opening, number
   treatment, backgrounds, music and custom moves each time (`references/move-bank.md`).
10. **Real interfaces, whole prompts, adult objects**: show an app the way viewers know it; a prompt types on screen in full, with
    the keyboard audible (`typing` with `dur`); an example person is made up, never a real third party without permission; objects
    are dark and premium (glow, big type, logos, mini-UIs), not cartoon 3D emoji on bright gradients.

A move the kit lacks (before/after, a slot-machine list, a logo morph) is built right in the plan as an `html` beat (example in
`shot-library.md`). Transitions are soft by default (`meta.trans: "auto"`); hard cuts are `meta.trans: "cut"`. Built-in moves:
the speaker snapping into the arch (`meta.open_zoom`), a white flash (`meta.flash_start`), glyph noise resolving into a pixel title
(`title` + `decode`), "IT'S CALLED" (`over_style: "caps"`), a warm light leak (`trans: "leak"`), a red strike through a
competitor's logo (`strike`). The 50/50 split with boxed captions is `meta.era: "2025"`.

## Pitfalls

- **Word indexes.** `w:N` points into `work/words.txt` of the clean cut. After re-cutting or `--words-only`, the numbers shift:
  re-check the plan.
- **Product names.** Whisper mangles names and splits hyphenated words; pass new names with `--vocab` and check
  `work/phrases.txt` after `init`.
- **Wide shots.** If the face is under ~300 px wide in the take, the close-up hits `face_scale_max` (2.2) and gets soft. Ask for
  takes where the face is about 40 % of the frame width.
- **Long numbers.** Numbers longer than 6 digits read better with `font: "serif"` (blur-in) than as a rolling odometer.
- **HyperFrames rules.** No video inside an element with `data-start`; animate only through `tl`; local fonts only. More in
  `engine-notes.md`.
- **Scores are not approval.** Script, lint and model scores are checks, not a verdict: the user judges the reel.

## Other languages

Every bundled font has Cyrillic except Instrument Serif. For Russian the engine sets the big italic caps to Noto Serif Display
(Playfair's italic Cyrillic "Т" reads like an apostrophe). Captions are cut by characters (16–20 per chunk). Keep product names in
Latin script. The CTA keeps its form (face close, italic connector, keyword in the accent) with the creator's own words; set the
keyword with `--cta` / `meta.cta_word`.

## Files

```
SKILL.md · README.md · ASSETS.md · LICENSE · THIRD_PARTY_NOTICES.md · requirements.txt
references/  shot-library · beat-planning · plan-format · engine-notes · move-bank · sound-design · sound-research
             style-profiles · beat-sheet-prompt
styles/      _defaults/style.json (engine fallback numbers) · _template/style-bible.md (skeleton)
examples/    plan.json (a fictional reel) · README.md
scripts/     prep · autoplan · plan_lint · build · snap · finish · qa · selftest · fetch_assets · sfx_gen · sfx_synth · common · _env (.py)
             face_track(.swift) · person_mask(.swift)
             reference/ fetch_reels · analyze_reference · make_skill · sfx_probe · sfx_extract · sfx_classify (.py)
assets/      base.css · runtime.js · fonts/ (+ LICENSES/) · vendor/gsap.min.js · sfx/<class>/ · music/
```
