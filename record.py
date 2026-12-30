"""
Record a real desktop workflow once, label each click with a free multimodal LLM,
and save a coordinate-free semantic workflow.json for zero-LLM replay.

Press ESC at any time to stop recording and generate workflow.json.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import time
from pathlib import Path

import requests
from dotenv import load_dotenv
from PIL import Image, ImageDraw
from pynput import keyboard, mouse

from apollo_locate import capture_screen, to_base64_jpeg

load_dotenv()

LABEL_PROMPT = (
    "A red circle and dot mark the exact UI element the user just clicked.\n"
    "Write ONE short, unambiguous instruction (under 15 words) telling a GUI grounding model "
    "what to click — prefer visible text labels (e.g. 'Click the Upload CSV button').\n"
    "Respond with JSON only: {\"target\": \"Click the ...\"}"
)


def annotate_click(img: Image.Image, x: int, y: int) -> Image.Image:
    """Draw a high-contrast marker at the recorded click location for the LLM labeler."""
    canvas = img.copy()
    draw = ImageDraw.Draw(canvas)
    r = 22
    draw.ellipse((x - r, y - r, x + r, y + r), outline="#FF3B30", width=5)
    draw.ellipse((x - 5, y - 5, x + 5, y + 5), fill="#FF3B30")
    return canvas


def get_labeler_config() -> tuple[str, str, str]:
    provider = os.getenv("PLANNER_PROVIDER", "gemini").strip().lower()
    if provider == "openrouter":
        return (
            "https://openrouter.ai/api/v1/chat/completions",
            os.getenv("OPENROUTER_API_KEY", "").strip(),
            os.getenv("OPENROUTER_MODEL", "openrouter/free").strip(),
        )
    return (
        "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions",
        os.getenv("GEMINI_API_KEY", "").strip(),
        os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite").strip(),
    )


def describe_click_with_llm(annotated_img: Image.Image) -> str:
    """Call a free multimodal LLM ONCE per recorded click to convert (x, y) into semantic text."""
    url, api_key, model = get_labeler_config()
    if not api_key:
        raise RuntimeError(
            "Missing GEMINI_API_KEY or OPENROUTER_API_KEY in .env (needed once during recording)."
        )

    img_b64 = to_base64_jpeg(annotated_img, quality=80)
    resp = requests.post(
        url,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        json={
            "model": model,
            "temperature": 0.1,
            "response_format": {"type": "json_object"},
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": LABEL_PROMPT},
                        {
                            "type": "image_url",
                            "image_url": {"url": f"data:image/jpeg;base64,{img_b64}"},
                        },
                    ],
                }
            ],
        },
        timeout=60,
    )
    resp.raise_for_status()
    raw = resp.json()["choices"][0]["message"]["content"].strip()
    raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw)
    data = json.loads(raw)
    return str(data["target"]).strip()


def record_workflow(output_path: Path, monitor_index: int = 1, skip_llm: bool = False) -> None:
    events: list[dict] = []
    typed_buffer: list[str] = []
    last_time = time.monotonic()

    def flush_text() -> None:
        nonlocal typed_buffer, last_time
        if typed_buffer:
            text = "".join(typed_buffer)
            events.append({"action": "type", "text": text, "press_enter": False, "wait_after": 0.4})
            typed_buffer = []
            last_time = time.monotonic()

    def on_click(x: float, y: float, button: mouse.Button, pressed: bool) -> None:
        nonlocal last_time
        if not pressed:
            return
        flush_text()
        now = time.monotonic()
        wait_after = round(min(max(now - last_time, 0.3), 3.0), 2)
        last_time = now

        img, off_x, off_y = capture_screen(monitor_index)
        local_x = int(round(x)) - off_x
        local_y = int(round(y)) - off_y
        btn = "right" if button == mouse.Button.right else "left"

        print(f"Recorded {btn} click at ({local_x}, {local_y})")
        events.append(
            {
                "action": "click",
                "button": btn,
                "local_x": local_x,
                "local_y": local_y,
                "screenshot": img,
                "wait_after": wait_after,
            }
        )

    def on_press(key: keyboard.Key | keyboard.KeyCode) -> bool | None:
        nonlocal last_time
        if key == keyboard.Key.esc:
            flush_text()
            print("\nESC pressed — stopping recorder.")
            return False
        if key == keyboard.Key.enter:
            if typed_buffer:
                events.append(
                    {
                        "action": "type",
                        "text": "".join(typed_buffer),
                        "press_enter": True,
                        "wait_after": 1.0,
                    }
                )
                typed_buffer.clear()
            else:
                events.append({"action": "hotkey", "keys": ["enter"], "wait_after": 0.8})
            last_time = time.monotonic()
        elif key == keyboard.Key.space:
            typed_buffer.append(" ")
        elif key == keyboard.Key.backspace:
            if typed_buffer:
                typed_buffer.pop()
        elif isinstance(key, keyboard.KeyCode) and key.char is not None:
            typed_buffer.append(key.char)
        return None

    print("Recording started! Perform your workflow, then press ESC to finish.")
    with mouse.Listener(on_click=on_click) as ml, keyboard.Listener(on_press=on_press) as kl:
        kl.join()
        ml.stop()

    print(f"\nProcessing {len(events)} recorded events...")
    workflow: list[dict] = []
    frames_dir = Path("recorded_frames")
    frames_dir.mkdir(exist_ok=True)

    click_idx = 0
    for ev in events:
        if ev["action"] == "click":
            click_idx += 1
            annotated = annotate_click(ev["screenshot"], ev["local_x"], ev["local_y"])
            annotated.save(frames_dir / f"click_{click_idx:02d}.png")
            if skip_llm:
                target = f"TODO: describe click at ({ev['local_x']}, {ev['local_y']})"
            else:
                target = describe_click_with_llm(annotated)
                print(f"  Click {click_idx} labeled -> '{target}'")
            workflow.append(
                {
                    "action": "click",
                    "button": ev["button"],
                    "target": target,
                    "wait_after": ev["wait_after"],
                }
            )
        else:
            workflow.append(ev)

    output_path.write_text(json.dumps(workflow, indent=2), encoding="utf-8")
    print(f"\nSaved {len(workflow)} semantic steps to {output_path}")
    print(f"Review annotated frames in {frames_dir}/, then run: python replay.py {output_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Record desktop actions into a semantic workflow.json.")
    parser.add_argument("--output", type=Path, default=Path("workflow.json"))
    parser.add_argument("--monitor", type=int, default=1)
    parser.add_argument(
        "--skip-llm",
        action="store_true",
        help="Capture annotated frames without calling an LLM (fill target labels manually).",
    )
    args = parser.parse_args()
    record_workflow(args.output, monitor_index=args.monitor, skip_llm=args.skip_llm)
