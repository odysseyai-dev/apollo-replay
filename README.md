# apollo-replay

**Semantic alternative to `pyautogui.locateOnScreen()` and SikuliX.** Record desktop workflows once, label clicked elements with a free multimodal LLM, and replay them in Python with **zero LLM calls** using [Apollo Click](https://odysseyai.dev/blog/introducing-apollo-click-gui-agent).

[Python 3.10+](https://www.google.com/search?q=https%3A%2F%2Fwww.python.org%2Fdownloads%2F)
[License: MIT](https://www.google.com/search?q=.%2FLICENSE)
[](https://odysseyai.dev/api)


![Apollo Click Speed Comparison](demo.gif)

---

## Why This Exists

- **`pyautogui.locateOnScreen()`** compares raw pixels, takes ~1–2s on 1080p full-screen scans, and raises `ImageNotFoundException` on slight zoom or rendering differences ([PyAutoGUI docs](https://pyautogui.readthedocs.io/en/latest/screenshot.html)).
- **SikuliX / OpenCV template matching** often requires maintaining separate cropped `.png` button sets per environment.
- **Full multimodal LLM agents** handle layout shifts, *but* calling an LLM on every step of a repeatable task is slow, non-deterministic, and expensive.

**`apollo-replay` takes the practical middle ground:**

1. **`record.py`** — captures real mouse clicks and typing with `pynput`, annotates each pre-click frame with a red dot, and asks a free multimodal LLM (Gemini Flash-Lite or OpenRouter) **once** to label each click into plain English inside `workflow.json`.
2. **`replay.py`** — runs `workflow.json` deterministically using `POST https://api.odysseyai.dev/v1/apollo/click` (180M non-autoregressive UI grounding model) with **zero LLM calls**.

## Quickstart (3 Commands)

> **Try before cloning:** Upload any screenshot to the **no-sign-in Playground** at [odysseyai.dev/playground](https://odysseyai.dev/playground). To get a free API key, sign in with **Google** or **GitHub** and generate one in a single click.

```bash
git clone https://github.com/odysseyai-dev/apollo-replay.git
cd apollo-replay
pip install -r requirements.txt
```

On **Ubuntu / Linux**, install the system packages required by `pyautogui`:

```bash
sudo apt update && sudo apt install -y scrot python3-tk python3-dev
```

Configure `.env`:

```bash
cp .env.example .env
```

```env
ODYSSEY_API_KEY=ody_live_your_key_here
ESCALATION_THRESHOLD=0.5

# Used ONLY during record.py (zero LLM calls during replay.py)
PLANNER_PROVIDER=gemini
GEMINI_API_KEY=your_gemini_api_key_here
GEMINI_MODEL=gemini-3.5-flash-lite
```

## Usage

### 1. Record a workflow once

```bash
python record.py --output workflow.json
```

Perform your clicks and typing normally, then press **ESC** to stop. The recorder saves marked screenshots in `recorded_frames/` and writes a clean, coordinate-free `workflow.json`:

```json
[
  {"action": "click", "button": "left", "target": "Click the browser address bar", "wait_after": 0.6},
  {"action": "type", "text": "https://odysseyai.dev", "press_enter": true, "wait_after": 1.0},
  {"action": "click", "button": "left", "target": "Click the API link in the top navigation bar", "wait_after": 1.4}
]
```

*(Pass `--skip-llm` to record annotated frames without calling any LLM and label targets manually.)*

### 2. Replay with zero LLM calls

```bash
python replay.py workflow.json --dry-run   # preview steps safely
python replay.py workflow.json             # execute live (failsafe: cursor to corner)
```

## Using `apollo_locate.py` Standalone

Replace `pyautogui.locateCenterOnScreen("submit.png")` directly in an existing Python script:

```python
from apollo_locate import click_element

click_element("Click the Submit button")
```

## Honest Benchmarks & Limitations

Apollo Click (180M parameters, `< 350 MB` footprint, ephemeral in-memory inference):

| Metric | Result |
| --- | --- |
| ScreenSpot-v2 overall (zero-shot) | 65.49% (833 / 1,272) |
| ScreenSpot-v2 text grounding | 79.94% (574 / 718) |
| ScreenSpot-v2 icon / visual glyph | 46.75% (259 / 554) |
| On-chip latency (P50, 1080p) | 26.47 ms (A10G) / 38.67 ms (L4) / 60.5 ms (T4) |
| End-to-end latency (P50, 1080p) | 66.42 ms (A10G) / 101.12 ms (L4) / 143.88 ms (T4) |

**Good fit vs. bad fit:**
- **Use Playwright / ARIA selectors** if you're automating a standard web app with a stable DOM.
- **Use this repo** for desktop software, legacy apps, remote desktops (Citrix/VDI), canvas UIs, games, or self-healing fallback when selectors break.
- **Prefer visible text labels** over unlabeled icons (`"Click the Export CSV button"` beats `"Click the top-right icon"`).
- **Keep `escalate` checks enabled** so low-confidence predictions raise `LookupError` instead of clicking the wrong button.

**Display caveats:**
- On **Linux**, `pyautogui` works most reliably on **X11 / Xorg** rather than Wayland.
- On **multi-monitor setups**, PyAutoGUI's [PyPI README](https://pypi.org/project/PyAutoGUI/) warns that secondary monitors are not reliable — stick to the primary display unless verified on your OS.
- On **high-DPI / macOS Retina displays**, check whether screenshot dimensions are 2× logical coordinates and scale `(x, y)` before clicking.

## Links

- **No-sign-in Playground & API Docs:** [odysseyai.dev](https://odysseyai.dev)
- **Full Blog Tutorial:** [PyAutoGUI locateOnScreen Alternative: Semantic UI Clicking in Python (2026)](https://odysseyai.dev/blog/pyautogui-locateonscreen-alternative-semantic-ui-clicking-in-python-2026)
- **Apollo Click Release Post:** [odysseyai.dev/blog/introducing-apollo-click-gui-agent](https://odysseyai.dev/blog/introducing-apollo-click-gui-agent)

## License

MIT — see [LICENSE](https://www.google.com/search?q=.%2FLICENSE).
