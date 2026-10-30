"""Stage 2: text layer when present, else render + clean + OCR. Also QR tokens and page hash."""

from dataclasses import dataclass, field

import cv2
import imagehash
import numpy as np
import pymupdf
from PIL import Image as PILImage

from app.pipeline import ocr
from app.pipeline.intake import open_doc

SCAN_DPI = 300
MIN_WORDS = 20


@dataclass(frozen=True)
class Line:
    text: str
    page: int  # 1-based
    box: tuple[float, float, float, float]  # page points
    confidence: float
    method: str  # text_layer | ocr


@dataclass
class Extraction:
    lines: list[Line] = field(default_factory=list)
    qr_tokens: list[str] = field(default_factory=list)
    phash: str | None = None

    @property
    def text(self) -> str:
        return "\n".join(line.text for line in self.lines)


def _looks_like_text(words: list[tuple[object, ...]]) -> bool:
    if len(words) < MIN_WORDS:
        return False
    chars = "".join(str(w[4]) for w in words)
    return sum(c.isalnum() for c in chars) / max(len(chars), 1) > 0.6


def _text_layer_lines(page: pymupdf.Page, page_no: int) -> list[Line]:
    grouped: dict[tuple[int, int], list[tuple[object, ...]]] = {}
    for w in page.get_text("words", sort=True):
        grouped.setdefault((int(w[5]), int(w[6])), []).append(w)
    lines = []
    for words in grouped.values():
        x0 = min(float(str(w[0])) for w in words)
        y0 = min(float(str(w[1])) for w in words)
        x1 = max(float(str(w[2])) for w in words)
        y1 = max(float(str(w[3])) for w in words)
        text = " ".join(str(w[4]) for w in words)
        lines.append(Line(text, page_no, (x0, y0, x1, y1), 1.0, "text_layer"))
    return lines


def _to_bgr(pix: pymupdf.Pixmap) -> ocr.Image:
    arr = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)
    code = {1: cv2.COLOR_GRAY2BGR, 3: cv2.COLOR_RGB2BGR, 4: cv2.COLOR_RGBA2BGR}[pix.n]
    out: ocr.Image = cv2.cvtColor(arr, code)
    return out


def extract(data: bytes, content_type: str) -> Extraction:
    result = Extraction()
    with open_doc(data, content_type) as doc:
        for index, page in enumerate(doc):
            page_no = index + 1
            words = page.get_text("words")
            text_layer = content_type == "application/pdf" and _looks_like_text(words)
            pix = page.get_pixmap(dpi=150 if text_layer else SCAN_DPI, alpha=False)
            img = _to_bgr(pix)
            if page_no == 1:
                result.phash = str(imagehash.phash(PILImage.fromarray(img[:, :, ::-1])))
            result.qr_tokens.extend(t for t in ocr.read_qr(img) if t not in result.qr_tokens)
            if text_layer:
                result.lines.extend(_text_layer_lines(page, page_no))
                continue
            cleaned = ocr.clean(img)
            scale = page.rect.width / cleaned.shape[1]
            for ln in ocr.recognise(cleaned):
                box = (ln.box[0] * scale, ln.box[1] * scale, ln.box[2] * scale, ln.box[3] * scale)
                result.lines.append(Line(ln.text, page_no, box, ln.score, "ocr"))
    return result
