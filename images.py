"""Turns task files into PNG images a vision model can read (ple-axiom).

Runs in the harness container: the file bytes come from the task container
through `Session.read_file`, so the task container needs no extra tools.

`region` zooms into part of a page: fractions (x0, y0, x1, y1) of the width
and height, 0 to 1. PDF regions are rendered on their own with `clip`, so a
large drawing sheet is never rendered whole at high resolution (the harness
container has 4 GB of memory).
"""

from __future__ import annotations

import base64
import io
from typing import Sequence

import fitz  # PyMuPDF
from PIL import Image

MAX_SIDE = 1600  # longest side sent to the model, in pixels
PAGE_DPI = 150  # a whole PDF page
MAX_PIXELS = 1600 * 1600  # cap on what a PDF render may allocate

Image.MAX_IMAGE_PIXELS = 400_000_000


def _png(img: Image.Image) -> str:
  if img.mode not in ("RGB", "L"):
    img = img.convert("RGB")
  img.thumbnail((MAX_SIDE, MAX_SIDE))
  buf = io.BytesIO()
  img.save(buf, format="PNG", optimize=True)
  return base64.b64encode(buf.getvalue()).decode("ascii")


NAMED = {
    "title_block": (0.70, 0.75, 1.0, 1.0),
    "q1": (0.0, 0.0, 0.5, 0.5), "q2": (0.5, 0.0, 1.0, 0.5),
    "q3": (0.0, 0.5, 0.5, 1.0), "q4": (0.5, 0.5, 1.0, 1.0),
    "top": (0.0, 0.0, 1.0, 0.5), "bottom": (0.0, 0.5, 1.0, 1.0),
    "left": (0.0, 0.0, 0.5, 1.0), "right": (0.5, 0.0, 1.0, 1.0),
    "notes": (0.70, 0.0, 1.0, 0.75),
}


def _region(region) -> tuple[float, float, float, float] | None:
  if not region:
    return None
  if isinstance(region, str):
    key = region.strip().lower()
    if key in ("full", "page", "all"):
      return None
    if key not in NAMED:
      raise ValueError("region must be 4 fractions or one of: " + ", ".join(NAMED))
    return NAMED[key]
  if len(region) != 4:
    raise ValueError("region needs 4 numbers: x0, y0, x1, y1 (fractions 0-1)")
  x0, y0, x1, y1 = (min(1.0, max(0.0, float(v))) for v in region)
  if x1 - x0 < 0.01 or y1 - y0 < 0.01:
    raise ValueError("region is empty; use x0 < x1 and y0 < y1, as fractions 0-1")
  return x0, y0, x1, y1


def prepare(
    data: bytes, path: str, page: int = 1, region: Sequence[float] | None = None
) -> tuple[str, str]:
  """Returns (base64 PNG, description) for an image file or a PDF page."""
  box = _region(region)
  if data[:5] == b"%PDF-" or path.lower().endswith(".pdf"):
    doc = fitz.open(stream=data, filetype="pdf")
    try:
      count = doc.page_count
      if not 1 <= page <= count:
        raise ValueError(f"page {page} is out of range; the PDF has {count}")
      pg = doc[page - 1]
      rect = pg.rect
      clip = rect
      if box:
        clip = fitz.Rect(
            rect.x0 + box[0] * rect.width,
            rect.y0 + box[1] * rect.height,
            rect.x0 + box[2] * rect.width,
            rect.y0 + box[3] * rect.height,
        )
      # the dpi that fits the clip in MAX_SIDE, up to 600 for small regions
      side_in = max(clip.width, clip.height) / 72
      dpi = min(600, max(72, int(MAX_SIDE / side_in))) if box else PAGE_DPI
      while (clip.width / 72 * dpi) * (clip.height / 72 * dpi) > MAX_PIXELS * 1.5 and dpi > 50:
        dpi = int(dpi * 0.8)
      pix = pg.get_pixmap(dpi=dpi, clip=clip)
      img = Image.open(io.BytesIO(pix.tobytes("png")))
      where = f", region {list(box)}" if box else ""
      text = ""
      if not box:
        words = len(pg.get_text("words"))
        text = f", {words} text words on the page (pdftotext can read them)"
      return (
          _png(img),
          f"PDF page {page} of {count}{where} at {dpi} dpi, {img.size[0]}x{img.size[1]}{text}",
      )
    finally:
      doc.close()
  img = Image.open(io.BytesIO(data))
  full = img.size
  if box:
    img = img.crop((
        int(box[0] * full[0]), int(box[1] * full[1]),
        int(box[2] * full[0]), int(box[3] * full[1]),
    ))
  where = f", region {list(box)}" if box else ""
  return _png(img), f"image {full[0]}x{full[1]}{where}, sent at up to {MAX_SIDE}px"
