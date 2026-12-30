"""Smoke-test the live model path on RGB frames, without reading cached poses."""
from pathlib import Path
import sys

import cv2

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from conversation import Session, VIDEOS
from frames import WIDTH, HEIGHT, MAX_FRAMES


def main():
    session = Session(live=True)
    row, _ = session.samples["19"]
    source = cv2.VideoCapture(str(VIDEOS / row["clip"]))
    frames = []
    try:
        fps = source.get(cv2.CAP_PROP_FPS)
        if not source.isOpened() or fps <= 0:
            raise RuntimeError("Cannot decode clip 19")
        i = 0
        while len(frames) < MAX_FRAMES:
            ok, image = source.read()
            if not ok:
                break
            if i / fps >= len(frames) / 15:
                h, w = image.shape[:2]
                ratio = min(WIDTH / w, HEIGHT / h)
                width, height = round(w * ratio), round(h * ratio)
                x, y = (WIDTH-width)//2, (HEIGHT-height)//2
                scaled = cv2.resize(image, (width, height))
                padded = cv2.copyMakeBorder(scaled, y, HEIGHT-height-y, x, WIDTH-width-x,
                                             cv2.BORDER_CONSTANT)
                frames.append(cv2.cvtColor(padded, cv2.COLOR_BGR2RGBA).tobytes())
            i += 1
    finally:
        source.release()
    result = session.recognize(b"".join(frames))
    print(result)
    assert result["frames"] == len(frames)
    assert result["action"] == "confirm_or_repeat" and result["candidate"] in session.phrases
    assert abs(sum(result["scores"].values()) - 1) < 0.001


if __name__ == "__main__":
    main()
