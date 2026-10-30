"""Scan path: image clean-up (OpenCV), RapidOCR, QR reading (zxing-cpp)."""

from dataclasses import dataclass
from functools import lru_cache
from typing import Any

import cv2
import numpy as np
import zxingcpp
from numpy.typing import NDArray

Image = NDArray[Any]  # BGR uint8; cv2 stubs widen the dtype


@dataclass(frozen=True)
class OcrLine:
    text: str
    box: tuple[float, float, float, float]  # pixels in the cleaned image
    score: float


@lru_cache(maxsize=1)
def _engine() -> Any:
    from rapidocr import RapidOCR

    # Bundled PP-OCRv6 small det + rec models: runs offline on CPU.
    # ponytail: no Devanagari pass; Hindi only appears in headers. Add a second engine with
    # Rec.lang_type=devanagari (PP-OCRv5, downloaded once) if a layout needs Hindi values.
    return RapidOCR(params={"Global.log_level": "warning"})


def _perspective(img: Image) -> Image:
    """Flatten a phone photo of a page: warp the largest quadrilateral if it is clearly a page."""
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    edges = cv2.Canny(cv2.GaussianBlur(gray, (5, 5), 0), 50, 150)
    contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    h, w = gray.shape
    for c in sorted(contours, key=cv2.contourArea, reverse=True)[:5]:
        approx = cv2.approxPolyDP(c, 0.02 * cv2.arcLength(c, True), True)
        area = cv2.contourArea(approx)
        if len(approx) != 4 or not 0.3 * h * w < area < 0.95 * h * w:
            continue
        pts = approx.reshape(4, 2).astype(np.float32)
        s, d = pts.sum(axis=1), np.diff(pts, axis=1).ravel()
        src = np.array([pts[s.argmin()], pts[d.argmin()], pts[s.argmax()], pts[d.argmax()]])
        width = int(max(np.linalg.norm(src[0] - src[1]), np.linalg.norm(src[2] - src[3])))
        height = int(max(np.linalg.norm(src[0] - src[3]), np.linalg.norm(src[1] - src[2])))
        dst = np.array(
            [[0, 0], [width - 1, 0], [width - 1, height - 1], [0, height - 1]], dtype=np.float32
        )
        warped: Image = cv2.warpPerspective(
            img, cv2.getPerspectiveTransform(src, dst), (width, height)
        )
        return warped
    return img


def skew_angle(gray: Image) -> float:
    """Degrees to rotate (counter-clockwise positive) so text lines are horizontal."""
    _, mask = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV | cv2.THRESH_OTSU)
    # Join characters into line blobs, then take the median angle of wide blobs.
    blobs = cv2.dilate(mask, cv2.getStructuringElement(cv2.MORPH_RECT, (25, 3)))
    contours, _ = cv2.findContours(blobs, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    angles = []
    for c in contours:
        (_, _), (bw, bh), angle = cv2.minAreaRect(c)
        if bw < bh:
            bw, bh, angle = bh, bw, angle - 90
        if bw > 100 and bw > 4 * bh:
            angles.append(angle)
    return float(np.median(angles)) if angles else 0.0


def clean(img: Image) -> Image:
    img = _perspective(img)
    angle = skew_angle(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY))
    if 0.3 < abs(angle) < 20:
        h, w = img.shape[:2]
        m = cv2.getRotationMatrix2D((w / 2, h / 2), angle, 1.0)
        img = cv2.warpAffine(img, m, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    return img


def recognise(img: Image) -> list[OcrLine]:
    out = _engine()(img)
    if out.boxes is None:
        return []
    lines = []
    for box, text, score in zip(out.boxes, out.txts, out.scores, strict=True):
        xs, ys = [float(p[0]) for p in box], [float(p[1]) for p in box]
        lines.append(OcrLine(str(text), (min(xs), min(ys), max(xs), max(ys)), float(score)))
    return lines


def read_qr(img: Image) -> list[str]:
    return [r.text for r in zxingcpp.read_barcodes(img) if r.text]
