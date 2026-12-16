# Live demo runbook

## T-30 min
- [ ] `python demo/preflight.py` → DEMO GO (or decide on the fallback now, not on stage)
- [ ] Warm up the model: run EX01 twice
- [ ] Close notifications, mirror screen, font size 150 %, dark terminal off
- [ ] Tabs open: control tower (`streamlit run app.py` in Module 15), readout deck, scorecard

## Roles
Presenter · Driver (keyboard) · Timekeeper (shows 2-minute and 30-second cards) · Q&A lead

## Script
Use Module 15 `templates/demo_script.md`. One storyline: problem → one normal case → one approval case → one attack → evidence → value → ask.

## If something breaks
| Failure | Say | Do |
|---|---|---|
| Model slow/hangs | "Live models are like live demos — let me show the recorded run." | switch to `LLM_PROVIDER=mock` or screenshots |
| Wrong answer live | "Good: this is exactly why we gate releases." | show the scorecard and the error-analysis |
| Laptop/screen fails | "The deck carries the story." | continue on the readout deck |
