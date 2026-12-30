# Apollo Click Semantic Record & Replay

Record a desktop workflow once, convert every clicked `(x, y)` into a plain-English target using a **free multimodal LLM (once)**, then replay `workflow.json` deterministically via **Apollo Click** with **zero LLM calls**.

<img src="demo.gif alt="Apollo Click Speed Comparison">

## 1. Install (Ubuntu Linux / X11)

```bash
sudo apt update
sudo apt install -y scrot python3-tk python3-dev
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Fill in `ODYSSEY_API_KEY` (one-click free key via Google/GitHub at [odysseyai.dev/api](https://odysseyai.dev/api)) and `GEMINI_API_KEY` (or `OPENROUTER_API_KEY`).

## 2. Record Once

```bash
python record.py --output workflow.json
```

Click and type normally, then press **ESC** to stop. The script draws a red marker on each pre-click screenshot (`recorded_frames/`), asks the free LLM once what UI element you clicked, and saves `workflow.json`.

## 3. Replay Without an LLM

```bash
python replay.py workflow.json --dry-run
python replay.py workflow.json
```
