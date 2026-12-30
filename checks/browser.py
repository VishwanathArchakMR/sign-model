"""Exercise replay and camera/file transport, with no real device or external calls."""
import json
import os
from pathlib import Path
import sys
from threading import Thread

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from run import serve, Session, count_frames


def exercise(browser, url, width):
    page = browser.new_page(viewport={"width": width, "height": 860})
    page.set_default_timeout(12000)
    errors = []
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    page.on("request", lambda r: errors.append(r.url) if r.url.startswith("http") and not r.url.startswith(url) else None)
    page.goto(url)
    page.wait_for_selector("#confirm:enabled")
    assert page.is_disabled("#speak")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    for i in range(12):
        page.select_option("#sample", index=i)
        page.wait_for_selector("#confirm:enabled")
        assert page.locator("#candidate").inner_text().strip()
    page.select_option("#sample", "02")
    page.get_by_text("Thank you so much.", exact=True).last.wait_for()
    page.click("#evidence summary")
    assert "Can I help you?" in page.inner_text("#truth")
    page.select_option("#language", "kn")
    page.fill("#correction", "ನಾನು ನಿಮಗೆ ಸಹಾಯ ಮಾಡಬಹುದೇ?")
    page.select_option("#language", "hi")
    assert "धन्यवाद" in page.input_value("#correction")
    page.select_option("#language", "kn")
    assert "ಸಹಾಯ" in page.input_value("#correction")
    page.click("#confirm")
    assert page.locator("#caption").get_attribute("lang") == "kn"
    assert page.is_enabled("#speak")
    page.click("#next")
    page.wait_for_selector("#discard:enabled")
    page.click("#discard")
    assert page.locator("#history li").count() == 1
    original = "Keep the address 42, please.\n<em>ಎಲ್ಲಿದೆ?</em>"
    page.fill("#message", original)
    page.click("#send")
    assert page.text_content("#caption") == original
    assert page.locator("#caption em").count() == 0
    with page.expect_download() as download:
        page.click("#save")
    rows = json.loads(download.value.path().read_text(encoding="utf-8"))
    assert len(rows) == 2 and rows[-1]["text"] == original
    page.click("#clear")
    assert page.locator("#history li").count() == 0 and page.is_disabled("#speak")
    assert not errors, errors
    page.close()


class Transport(Session):
    """Only the inference step is replaced. Check actual RGBA uploads."""
    def __init__(self):
        super().__init__()
        self.engine = True
        self.calls = []

    def sample(self, key):
        return dict(action="confirm_or_repeat", candidate="can_i_help_you", source="test")

    def recognize(self, payload):
        self.calls.append(count_frames(len(payload)))
        return dict(action="retake", source="transport test")


def capture(browser, url, session):
    page = browser.new_page(permissions=["camera"])
    page.set_default_timeout(15000)
    page.goto(url)
    page.wait_for_selector("#camera")
    video = ROOT / "ISL-CSLTR_Six_Phrases/can_i_help_you/02.mp4"
    page.set_input_files("#file", video)
    page.get_by_text("TRANSPORT TEST", exact=True).wait_for()
    assert len(session.calls) == 1 and page.is_disabled("#confirm")
    page.click("#camera")
    page.click("#record")
    page.click("#finish")
    page.get_by_text("TRANSPORT TEST", exact=True).wait_for()
    assert len(session.calls) == 2 and page.is_disabled("#confirm")
    assert page.evaluate("document.querySelector('video').srcObject === null")
    page.close()


with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.environ.get("CHROMIUM"),
                                 args=["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"])
    with serve(Session()) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        origin = "http://" + server.address + "/"
        try:
            for width in (375, 1280):
                exercise(browser, origin, width)
            server.session = Transport()
            capture(browser, origin, server.session)
            print("Replay, confirmation, correction, export, file and fake-camera transport passed")
        finally:
            browser.close()
            server.shutdown()
