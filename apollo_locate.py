import base64
import io
import os
import time
import mss
import pyautogui
import requests
from dotenv import load_dotenv
from PIL import Image

load_dotenv()
pyautogui.FAILSAFE = True  # Move cursor to a primary-monitor corner to abort


def capture_screen(monitor_index: int = 1) -> tuple[Image.Image, int, int]:
    with mss.mss() as sct:
        mon = sct.monitors[monitor_index]
        raw = sct.grab(mon)
        img = Image.frombytes("RGB", raw.size, raw.bgra, "raw", "BGRX")
        return img, mon["left"], mon["top"]


def to_base64_png(img: Image.Image) -> str:
    buf = io.BytesIO()
    img.convert("RGB").save(buf, format="PNG", optimize=True)
    return base64.b64encode(buf.getvalue()).decode("utf-8")


def to_base64_jpeg(img: Image.Image, quality: int = 80) -> str:
    buf = io.BytesIO()
    img.convert("RGB").save(buf, format="JPEG", quality=quality)
    return base64.b64encode(buf.getvalue()).decode("utf-8")


def locate_element(
    instruction: str,
    threshold: float = 0.3,
    monitor_index: int = 1,
) -> tuple[int, int, float, dict]:
    """Semantic alternative to pyautogui.locateCenterOnScreen() for the primary monitor."""
    api_key = os.getenv("ODYSSEY_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("Set ODYSSEY_API_KEY in your .env file first.")

    img, off_x, off_y = capture_screen(monitor_index)
    t0 = time.perf_counter()
    resp = requests.post(
        "https://api.odysseyai.dev/v1/apollo/click",
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        json={
            "image": to_base64_png(img),
            "instruction": instruction,
            "escalation_threshold": threshold,
        },
        timeout=30,
    )
    resp.raise_for_status()
    data = resp.json()
    data["client_rtt_ms"] = round((time.perf_counter() - t0) * 1000, 1)

    if data.get("escalate"):
        raise LookupError(
            f"Low confidence ({data['confidence']:.2f} < {threshold:.2f}) for '{instruction}'"
        )

    # Note: on high-DPI/Retina displays, verify whether x/y need scaling to logical coords.
    x = off_x + int(round(data["x"]))
    y = off_y + int(round(data["y"]))
    return x, y, float(data["confidence"]), data


def click_element(instruction: str, threshold: float = 0.3, button: str = "left") -> dict:
    x, y, conf, data = locate_element(instruction, threshold=threshold)
    print(
        f"  -> '{instruction}' at ({x}, {y}) "
        f"[conf={conf:.2f}, compute={data.get('total_compute_ms')}ms, rtt={data['client_rtt_ms']}ms]"
    )
    if button == "right":
        pyautogui.rightClick(x, y)
    elif button == "double":
        pyautogui.doubleClick(x, y)
    else:
        pyautogui.click(x, y)
    return data
