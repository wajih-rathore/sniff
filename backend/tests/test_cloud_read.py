"""Settings > AI > Read scans and photos: pictures go to the cloud provider only when the user turned it on, pictures
without text never go, a failure falls back to this laptop's OCR, and several pictures are read at once. Every request
goes to the mocked transport of test_ai_providers: no real API is called."""
import base64
import io
import threading
import time

import pytest
from PIL import Image, ImageDraw, ImageFont

from sniff import ai_settings
from sniff.ai import llm
from sniff.ingest import ocr, readers, scan
from test_ai_providers import _openai_reply, sent, store, use  # noqa: F401  the fixtures and the fake HTTP transport

READ = "METRO GAS LTD\nAmount Due Rs. 4,320"


@pytest.fixture(autouse=True)
def cloud_ready(monkeypatch):
    monkeypatch.setattr(ocr, "_cloud_off_until", 0.0)  # a failure in another test pauses the cloud for a minute


def picture(path, text="Gas bill, amount due 4320"):
    img = Image.new("RGB", (1200, 900), "white")
    if text:
        ImageDraw.Draw(img).text((80, 400), text, fill="black", font=ImageFont.load_default(size=60))
    img.save(path)


def test_the_choice_is_asked_again_for_another_provider(conn, store):
    use(conn, "openai")
    assert use(conn, "openai", read_images=True)["read_images"] is True
    assert use(conn, "anthropic", read_images=True)["read_images"] is False  # agreed for the other provider, not this one
    use(conn, "openai")
    assert use(conn, "openai", read_images=True, base_url="https://other.example.test/v1")["read_images"] is False
    assert use(conn, "openai")["read_images"] is False  # a save without it turns it off


def test_off_by_default_nothing_is_sent(conn, tmp_path, sent):
    use(conn, "openai")
    picture(tmp_path / "bill.png")
    scan.scan(conn, tmp_path, ai=False)
    assert not sent  # read on this laptop
    assert "4320" in conn.execute("SELECT group_concat(text) FROM chunks WHERE page > 0").fetchone()[0]


def test_a_picture_is_read_by_the_provider_and_one_without_text_is_never_sent(conn, tmp_path, sent):
    use(conn, "openai")
    use(conn, "openai", read_images=True)
    sent.reply = lambda req: _openai_reply(READ)
    picture(tmp_path / "bill.png")
    picture(tmp_path / "beach.png", text="")
    scan.scan(conn, tmp_path, ai=False)
    (url, _, body), = sent  # one request: the beach photo stayed here
    content = body["messages"][0]["content"]
    assert url.endswith("/chat/completions") and content[0]["text"] == llm.READ_IMAGE
    image = content[1]["image_url"]["url"]
    assert image.startswith("data:image/jpeg;base64,")
    assert max(Image.open(io.BytesIO(base64.b64decode(image.split(",", 1)[1]))).size) <= 1600
    text = conn.execute("SELECT text FROM chunks c JOIN files f ON f.id=c.file_id WHERE f.path LIKE '%bill.png' AND page=1").fetchone()[0]
    assert text == READ.replace("\n", " ")  # the chunk keeps the words, one space apart


def test_claude_gets_the_picture_as_an_image_block(conn, sent):
    use(conn, "anthropic")
    use(conn, "anthropic", read_images=True)
    sent.reply = lambda req: (200, {
        "id": "msg_1", "type": "message", "role": "assistant", "model": "claude-haiku-5-5", "stop_reason": "end_turn",
        "content": [{"type": "text", "text": READ}], "usage": {"input_tokens": 1, "output_tokens": 1}})
    img = Image.new("RGB", (3000, 2000), "white")
    assert ocr.cloud(img) == READ
    (url, _, body), = sent
    image, instruction = body["messages"][0]["content"]
    assert url.startswith("https://api.anthropic.com/v1/messages") and instruction["text"] == llm.READ_IMAGE
    assert image["type"] == "image" and image["source"]["media_type"] == "image/jpeg"
    assert body["output_config"] == {"effort": "low"}


def test_when_the_provider_fails_this_laptop_reads_it_and_waits_before_trying_again(conn, tmp_path, sent):
    use(conn, "openai")
    use(conn, "openai", read_images=True)
    sent.reply = lambda req: _openai_reply("", status=500)
    picture(tmp_path / "bill.png")
    scan.scan(conn, tmp_path, ai=False)
    assert "4320" in conn.execute("SELECT group_concat(text) FROM chunks WHERE page > 0").fetchone()[0]
    tries = len(sent)
    assert tries >= 1 and ocr.cloud(Image.new("RGB", (100, 100))) is None and len(sent) == tries  # paused: not sent


def test_pictures_are_read_four_at_a_time(conn, tmp_path, monkeypatch):
    at_once, most, lock = [0], [0], threading.Lock()

    def slow_cloud(data):
        with lock:
            at_once[0] += 1
            most[0] = max(most[0], at_once[0])
        time.sleep(0.4)
        with lock:
            at_once[0] -= 1
        return READ
    monkeypatch.setattr(ocr, "cloud_on", lambda: True)
    monkeypatch.setattr(ocr, "cloud", slow_cloud)
    monkeypatch.setattr(ocr, "has_text", lambda data: True)
    for i in range(8):
        picture(tmp_path / f"p{i}.png", f"Receipt {i}")  # different files: identical ones are kept once, as copies
    t = time.monotonic()
    scan.scan(conn, tmp_path, ai=False)
    took = time.monotonic() - t
    assert most[0] == readers.AHEAD and took < 8 * 0.4 * 0.6  # one at a time would take 3.2 s
    assert conn.execute("SELECT count(*) FROM chunks WHERE page=1 AND text=?", (READ.replace("\n", " "),)).fetchone()[0] == 8
    assert readers.ahead() == 0


def test_groq_reads_pictures_with_its_vision_model(conn, sent):
    use(conn, "openai", base_url="https://api.groq.com/openai/v1", model="openai/gpt-oss-20b")  # the preset's text model
    use(conn, "openai", base_url="https://api.groq.com/openai/v1", model="openai/gpt-oss-20b", read_images=True)
    sent.reply = lambda req: _openai_reply(READ)
    assert ocr.cloud(Image.new("RGB", (800, 600), "white")) == READ
    (_, _, body), = sent
    assert body["model"] == llm.GROQ_VISION
