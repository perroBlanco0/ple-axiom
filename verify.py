"""Deterministic checks on deliverable files (ple-axiom).

Each check opens the file with a real parser in the harness container and
returns short findings. They never change a file; the model fixes what they
report.
"""

from __future__ import annotations

import io
import re
import zipfile

XL_ERRORS = ("#REF!", "#DIV/0!", "#VALUE!", "#NAME?", "#N/A", "#NUM!", "#NULL!")
PLACEHOLDER = re.compile(r"\b(TODO|TBD|XXX|lorem ipsum|\[insert[^\]]*\]|PLACEHOLDER)\b", re.I)


def _xlsx(data: bytes) -> list[str]:
  import openpyxl  # pylint: disable=g-import-not-at-top

  out = []
  wb_f = openpyxl.load_workbook(io.BytesIO(data), data_only=False, read_only=True)
  wb_v = openpyxl.load_workbook(io.BytesIO(data), data_only=True, read_only=True)
  formulas = cached = 0
  for ws_f in wb_f.worksheets:
    ws_v = wb_v[ws_f.title]
    bad, rows = [], 0
    for row_f, row_v in zip(ws_f.iter_rows(), ws_v.iter_rows()):
      rows += 1
      for c_f, c_v in zip(row_f, row_v):
        f, v = c_f.value, c_v.value
        if isinstance(f, str) and f.startswith("="):
          formulas += 1
          if v is not None:
            cached += 1
          if "#REF!" in f:
            bad.append(f"{c_f.coordinate} formula has #REF!")
        if isinstance(v, str) and v.strip() in XL_ERRORS:
          bad.append(f"{c_f.coordinate} = {v.strip()}")
        if isinstance(v, str) and PLACEHOLDER.search(v):
          bad.append(f"{c_f.coordinate} possible placeholder text {v[:40]!r} (keep it if intended)")
      if rows > 20000:
        break
    if rows <= 1:
      out.append(f"sheet {ws_f.title!r} is empty")
    if bad:
      out.append(f"sheet {ws_f.title!r}: " + "; ".join(bad[:12]))
  if formulas and not cached:
    out.append(
        f"{formulas} formulas have no cached values (openpyxl does not compute them): "
        "graders that read values see empty cells. Recalculate (e.g. LibreOffice "
        "headless) or also write the computed numbers."
    )
  return out


def _docx(data: bytes) -> list[str]:
  import docx  # pylint: disable=g-import-not-at-top

  d = docx.Document(io.BytesIO(data))
  text = "\n".join(p.text for p in d.paragraphs)
  for t in d.tables:
    for r in t.rows:
      text += "\n" + " | ".join(c.text for c in r.cells)
  out = []
  words = len(text.split())
  if words < 80:
    out.append(f"only {words} words: the document looks unfinished")
  for m in list(PLACEHOLDER.finditer(text))[:5]:
    out.append(f"possible placeholder text {m.group(0)!r} (keep it if intended)")
  heads = [p.text.strip() for p in d.paragraphs if p.style.name.lower().startswith("heading") and p.text.strip()]
  if heads:
    out.append("headings: " + " / ".join(heads[:25]))
  return out


def _ifc(data: bytes) -> list[str]:
  import ifcopenshell  # pylint: disable=g-import-not-at-top

  f = ifcopenshell.file.from_string(data.decode("utf-8", "replace"))
  out = [f"schema {f.schema}"]
  if f.schema.upper() != "IFC4":
    out.append("schema is not IFC4; tasks usually ask for IFC4")
  products = f.by_type("IfcProduct")
  counts: dict[str, int] = {}
  for p in products:
    counts[p.is_a()] = counts.get(p.is_a(), 0) + 1
  out.append("products: " + ", ".join(f"{k} {v}" for k, v in sorted(counts.items(), key=lambda kv: -kv[1])[:15]))
  no_geom = sum(1 for p in products if getattr(p, "Representation", None) is None and not p.is_a("IfcSpatialElement"))
  if no_geom:
    out.append(f"{no_geom} products have no geometry (Representation)")
  if not f.by_type("IfcProject"):
    out.append("no IfcProject")
  return out


def _pdf(data: bytes) -> list[str]:
  import fitz  # pylint: disable=g-import-not-at-top

  doc = fitz.open(stream=data, filetype="pdf")
  words = sum(len(p.get_text("words")) for p in doc)
  out = [f"{doc.page_count} pages, {words} words"]
  if words < 50:
    out.append("almost no text: the PDF looks empty or is only images")
  return out


def _text(data: bytes) -> list[str]:
  text = data.decode("utf-8", "replace")
  out = []
  if len(text.strip()) < 40:
    out.append("almost empty")
  for m in list(PLACEHOLDER.finditer(text))[:5]:
    out.append(f"possible placeholder text {m.group(0)!r} (keep it if intended)")
  return out


CHECKS = {
    ".xlsx": _xlsx, ".xlsm": _xlsx, ".docx": _docx, ".ifc": _ifc, ".pdf": _pdf,
    ".md": _text, ".txt": _text, ".csv": _text, ".json": _text,
}


def check(path: str, data: bytes) -> str:
  """Returns one line of findings for a deliverable file."""
  ext = "." + path.rsplit(".", 1)[-1].lower() if "." in path else ""
  if not data:
    return f"{path}: EMPTY FILE"
  if ext in (".docx", ".xlsx", ".xlsm", ".pptx") and not zipfile.is_zipfile(io.BytesIO(data)):
    return f"{path}: NOT A REAL {ext} FILE (not a zip package); create it with a library"
  fn = CHECKS.get(ext)
  if not fn:
    return f"{path}: {len(data)} bytes"
  try:
    findings = fn(data)
  except Exception as exc:  # pylint: disable=broad-except
    return f"{path}: FAILED TO OPEN ({type(exc).__name__}: {str(exc)[:160]})"
  return f"{path}: {len(data)} bytes; " + ("; ".join(findings) if findings else "ok")
