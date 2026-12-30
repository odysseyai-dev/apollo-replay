"""
Replay a semantic workflow.json deterministically using Apollo Click — ZERO LLM calls.
"""

from __future__ import annotations

import argparse
import json
import os
import time
from pathlib import Path

import pyautogui
from dotenv import load_dotenv

from apollo_locate import click_element

load_dotenv()
pyautogui.FAILSAFE = True


def replay_workflow(
    workflow_path: Path,
    dry_run: bool = False,
    retries: int = 1,
) -> None:
    threshold = float(os.getenv("ESCALATION_THRESHOLD", "0.3"))
    steps = json.loads(workflow_path.read_text(encoding="utf-8"))
    print(f"Replaying {len(steps)} steps from {workflow_path} (zero LLM calls)")

    for idx, step in enumerate(steps, start=1):
        action = step["action"].lower()
        print(f"[{idx}/{len(steps)}] {action}")

        if action == "click":
            target = step["target"]
            button = step.get("button", "left")
            if dry_run:
                print(f"  [DRY RUN] Would click ({button}): {target!r}")
            else:
                for attempt in range(retries + 1):
                    try:
                        click_element(target, threshold=threshold, button=button)
                        break
                    except LookupError as exc:
                        if attempt < retries:
                            print(f"  Retry {attempt + 1}/{retries} after low confidence: {exc}")
                            time.sleep(1.0)
                        else:
                            raise
        elif action == "type":
            if dry_run:
                print(f"  [DRY RUN] Would type: {step['text']!r}")
            else:
                pyautogui.write(step["text"], interval=0.02)
                if step.get("press_enter", False):
                    pyautogui.press("enter")
        elif action == "hotkey":
            if dry_run:
                print(f"  [DRY RUN] Would press: {step['keys']}")
            else:
                pyautogui.hotkey(*step["keys"])
        elif action == "scroll":
            if not dry_run:
                pyautogui.scroll(int(step.get("amount", -400)))
        elif action == "wait":
            time.sleep(float(step.get("seconds", 1.0)))

        time.sleep(float(step.get("wait_after", 0.5)))

    print("Replay completed.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Replay workflow.json via Apollo Click with zero LLM calls.")
    parser.add_argument("workflow", type=Path, nargs="?", default=Path("workflow.json"))
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--retries", type=int, default=1)
    args = parser.parse_args()
    replay_workflow(args.workflow, dry_run=args.dry_run, retries=args.retries)
