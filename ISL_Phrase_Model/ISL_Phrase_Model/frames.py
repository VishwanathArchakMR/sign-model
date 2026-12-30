"""Fixed, tightly packed canvas RGBA. Accept no paths or media container metadata."""
WIDTH, HEIGHT = 384, 288
FRAME_BYTES = WIDTH * HEIGHT * 4
MIN_FRAMES, MAX_FRAMES = 3, 150


def count_frames(size):
    count, extra = divmod(size, FRAME_BYTES)
    if extra or not MIN_FRAMES <= count <= MAX_FRAMES:
        raise ValueError("Expected 3–150 complete frames")
    return count


def rgb_frames(payload):
    import numpy as np
    count = count_frames(len(payload))
    frames = np.frombuffer(payload, dtype=np.uint8).reshape(count, HEIGHT, WIDTH, 4)
    for frame in frames:
        yield np.ascontiguousarray(frame[:, :, :3])
