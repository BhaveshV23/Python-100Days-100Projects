import time
import mss
import numpy as np
from pynput.keyboard import Controller, Key

keyboard = Controller()

# Tune these coordinates for your monitor and Chrome window (open chrome://dino).
# Box covers the ground cacti lane and a slightly higher band for flying birds.
DETECT_BOX = {
    "top": 330,
    "left": 560,
    "width": 110,
    "height": 75,
}

# Pixel luminance threshold for obstacles (works in day mode; invert or recalibrate for night mode)
DARK_THRESHOLD = 110
MIN_DARK_PIXELS = 35
COOLDOWN_SECONDS = 0.14


def is_obstacle_ahead(frame_bgra: np.ndarray) -> bool:
    # Convert BGRA to grayscale
    gray = (
        0.114 * frame_bgra[:, :, 0]
        + 0.587 * frame_bgra[:, :, 1]
        + 0.299 * frame_bgra[:, :, 2]
    )

    # Focus on the front half of the detection window for faster reaction
    roi = gray[:, : DETECT_BOX["width"] // 2]
    dark_count = int(np.count_nonzero(roi < DARK_THRESHOLD))
    return dark_count >= MIN_DARK_PIXELS


def jump() -> None:
    keyboard.press(Key.space)
    time.sleep(0.05)
    keyboard.release(Key.space)


def run_bot(duration_seconds: float = 120.0) -> None:
    print("Switch to chrome://dino. Starting in 3 seconds...")
    time.sleep(3.0)

    # Start the game if it is sitting on the title screen
    jump()
    last_jump = 0.0
    start_time = time.monotonic()

    with mss.mss() as sct:
        while (time.monotonic() - start_time) < duration_seconds:
            raw = np.array(sct.grab(DETECT_BOX), dtype=np.float32)
            now = time.monotonic()

            if is_obstacle_ahead(raw) and (now - last_jump) > COOLDOWN_SECONDS:
                jump()
                last_jump = now

            # Small sleep yields CPU without noticeably hurting frame checks
            time.sleep(0.01)

    print("Bot session finished.")


if __name__ == "__main__":
    run_bot()