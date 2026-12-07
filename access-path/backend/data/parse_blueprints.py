import os
import re
import json
import pymupdf
import Quartz
import Vision
from Foundation import NSURL

BASE_DIR = Path(__file__).resolve().parent
RAW_DIR = str(BASE_DIR / "raw_pdfs")
OUT_DIR = str(BASE_DIR / "processed")
os.makedirs(OUT_DIR, exist_ok=True)


def ocr_tile_vision(image_path: str) -> list[tuple[str, float, float]]:
    url = NSURL.fileURLWithPath_(os.path.abspath(image_path))
    source = Quartz.CGImageSourceCreateWithURL(url, None)
    cg_image = Quartz.CGImageSourceCreateImageAtIndex(source, 0, None)

    request = Vision.VNRecognizeTextRequest.alloc().init()
    request.setRecognitionLevel_(Vision.VNRequestTextRecognitionLevelAccurate)
    request.setUsesLanguageCorrection_(False)
    request.setMinimumTextHeight_(0.005)

    handler = Vision.VNImageRequestHandler.alloc().initWithCGImage_options_(cg_image, None)
    success, error = handler.performRequests_error_([request], None)
    if not success:
        raise RuntimeError(f"Vision OCR failed: {error}")

    detections = []
    for obs in request.results():
        text = obs.topCandidates_(1)[0].string().strip()
        bbox = obs.boundingBox()
        cx = bbox.origin.x + (bbox.size.width / 2.0)
        cy = 1.0 - (bbox.origin.y + (bbox.size.height / 2.0))
        detections.append((text, cx, cy))
    return detections


def parse_vector_pdf(pdf_filename: str, building: str, floor_patterns: dict[int, tuple[int, str]]) -> list[dict]:
    """Exact vector text extraction for CAD PDFs with embedded text (Barbelin)."""
    pdf_path = os.path.join(RAW_DIR, pdf_filename)
    doc = pymupdf.open(pdf_path)
    extracted_nodes = []

    for page_idx, (floor_num, pattern) in floor_patterns.items():
        page = doc.load_page(page_idx)
        rect = page.rect

        web_png = os.path.join(OUT_DIR, f"{building.lower()}_floor_{floor_num}.png")
        page.get_pixmap(dpi=150).save(web_png)

        seen_ids = set()
        for x0, y0, x1, y1, text, *_ in page.get_text("words"):
            clean = re.sub(r"[^A-Z0-9]", "", text.strip().upper())
            if clean == "XXX" or not re.match(pattern, clean):
                continue
            node_id = f"{building.lower()}_f{floor_num}_{clean.lower()}"
            if node_id in seen_ids:
                continue
            seen_ids.add(node_id)

            cx = (x0 + x1) / 2.0
            cy = (y0 + y1) / 2.0
            extracted_nodes.append({
                "id": node_id,
                "building": building,
                "floor": floor_num,
                "label": f"{building} {clean}",
                "type": "room",
                "accessible": True,
                "canvas_x": round((cx / rect.width) * 1000, 2),
                "canvas_y": round((cy / rect.height) * 1000, 2),
            })

    return extracted_nodes


def parse_ocr_pdf(
    pdf_filename: str,
    building: str,
    floor_patterns: dict[int, tuple[int, str]],
    dpi: int = 600,
) -> list[dict]:
    """High-res 600 DPI 4x3 tiled Apple Vision OCR for CAD-stroke PDFs."""
    pdf_path = os.path.join(RAW_DIR, pdf_filename)
    if not os.path.exists(pdf_path):
        print(f"Skipping missing PDF: {pdf_path}")
        return []

    doc = pymupdf.open(pdf_path)
    extracted_nodes = []
    cols, rows, overlap = 4, 3, 0.18

    for page_idx, (floor_num, pattern) in floor_patterns.items():
        if page_idx >= len(doc):
            continue
        page = doc.load_page(page_idx)
        rect = page.rect

        web_png = os.path.join(OUT_DIR, f"{building.lower()}_floor_{floor_num}.png")
        page.get_pixmap(dpi=150).save(web_png)

        seen_ids = set()
        tile_w = rect.width / cols
        tile_h = rect.height / rows

        for r in range(rows):
            for c in range(cols):
                x0 = max(0, c * tile_w - overlap * tile_w)
                y0 = max(0, r * tile_h - overlap * tile_h)
                x1 = min(rect.width, (c + 1) * tile_w + overlap * tile_w)
                y1 = min(rect.height, (r + 1) * tile_h + overlap * tile_h)
                clip = pymupdf.Rect(x0, y0, x1, y1)

                tmp_tile = os.path.join(OUT_DIR, f"_tile_{building.lower()}_f{floor_num}_{r}_{c}.png")
                page.get_pixmap(dpi=dpi, clip=clip).save(tmp_tile)
                detections = ocr_tile_vision(tmp_tile)
                os.remove(tmp_tile)

                for raw_text, tx, ty in detections:
                    # Split on non-alphanumeric so boxed labels like "[366]" or "366/367" separate cleanly
                    tokens = re.findall(r"[A-Z0-9]+", raw_text.upper())
                    for clean in tokens:
                        if clean == "XXX" or not re.match(pattern, clean):
                            continue
                        node_id = f"{building.lower()}_f{floor_num}_{clean.lower()}"
                        if node_id in seen_ids:
                            continue
                        seen_ids.add(node_id)

                        page_x = x0 + tx * (x1 - x0)
                        page_y = y0 + ty * (y1 - y0)
                        extracted_nodes.append({
                            "id": node_id,
                            "building": building,
                            "floor": floor_num,
                            "label": f"{building} {clean}",
                            "type": "room",
                            "accessible": True,
                            "canvas_x": round((page_x / rect.width) * 1000, 2),
                            "canvas_y": round((page_y / rect.height) * 1000, 2),
                        })

    return extracted_nodes


def merge_and_save_building_nodes(building: str, new_nodes: list[dict]):
    out_json = os.path.join(OUT_DIR, f"{building.lower()}_nodes.json")
    merged = {}
    if os.path.exists(out_json):
        for n in json.load(open(out_json)):
            merged[n["id"].lower()] = n
    before = len(merged)
    for n in new_nodes:
        key = n["id"].lower()
        if key not in merged:
            merged[key] = n
    result = sorted(merged.values(), key=lambda n: (n["floor"], n["id"]))
    with open(out_json, "w") as f:
        json.dump(result, f, indent=2)
    print(f"{building}: {before} existing -> {len(result)} total room nodes (+{len(result) - before} new) -> {out_json}")


if __name__ == "__main__":
    print("Available raw PDFs:", sorted(os.listdir(RAW_DIR)))

    # 1. Barbelin Hall
    barbelin_nodes = parse_vector_pdf(
        "23031_SJU_BarbelinHall_Survey_230317.pdf",
        "Barbelin",
        {
            0: (0, r"^G\d{2}[A-Z]?$"),
            1: (1, r"^1\d{2}[A-Z]?$"),
            2: (2, r"^2\d{2}[A-Z]?$"),
            3: (3, r"^M\d{3}[A-Z]?$"),
            4: (4, r"^3\d{2}[A-Z]?$"),
        },
    )
    merge_and_save_building_nodes("Barbelin", barbelin_nodes)

    # 2. Bellarmine Hall
    bellarmine_nodes = []
    bellarmine_nodes.extend(parse_ocr_pdf("Bellarmine_FloorPlan_Ground.pdf", "Bellarmine", {0: (0, r"^(G|0)\d{2}[A-Z]?$")}))
    bellarmine_nodes.extend(parse_ocr_pdf("Bellarmine_FloorPlan_01.pdf", "Bellarmine", {0: (1, r"^1\d{2}[A-Z]?$")}))
    merge_and_save_building_nodes("Bellarmine", bellarmine_nodes)

    # 3. Merion Hall & 4. Mandeville Hall (auto-detect PDF filenames in raw_pdfs)
    for fname in sorted(os.listdir(RAW_DIR)):
        low = fname.lower()
        if "merion" in low and low.endswith(".pdf"):
            m_nodes = []
            if "00" in low or "basement" in low or "ground" in low:
                m_nodes = parse_ocr_pdf(fname, "Merion", {0: (0, r"^G\d{1,2}[A-Z]?$")})
            elif "01" in low or "1st" in low:
                m_nodes = parse_ocr_pdf(fname, "Merion", {0: (1, r"^1\d{2}[A-Z]?$")})
            elif "02" in low or "2nd" in low:
                m_nodes = parse_ocr_pdf(fname, "Merion", {0: (2, r"^2\d{2}[A-Z]?$")})
            elif "03" in low or "3rd" in low:
                m_nodes = parse_ocr_pdf(fname, "Merion", {0: (3, r"^3\d{2}[A-Z]?$")})
            else:
                m_nodes = parse_ocr_pdf(
                    fname,
                    "Merion",
                    {
                        0: (0, r"^G\d{1,2}[A-Z]?$"),
                        1: (1, r"^1\d{2}[A-Z]?$"),
                        2: (2, r"^2\d{2}[A-Z]?$"),
                        3: (3, r"^3\d{2}[A-Z]?$"),
                    },
                )
            merge_and_save_building_nodes("Merion", m_nodes)

        if "mandeville" in low and low.endswith(".pdf"):
            mv_nodes = []
            if "01" in low or "1st" in low:
                mv_nodes = parse_ocr_pdf(fname, "Mandeville", {0: (1, r"^1\d{2}[A-Z]?$")})
            elif "02" in low or "2nd" in low:
                mv_nodes = parse_ocr_pdf(fname, "Mandeville", {0: (2, r"^2\d{2}[A-Z]?$")})
            elif "03" in low or "3rd" in low:
                mv_nodes = parse_ocr_pdf(fname, "Mandeville", {0: (3, r"^3\d{2}[A-Z]?$")})
            else:
                mv_nodes = parse_ocr_pdf(
                    fname,
                    "Mandeville",
                    {
                        0: (1, r"^1\d{2}[A-Z]?$"),
                        1: (2, r"^2\d{2}[A-Z]?$"),
                        2: (3, r"^3\d{2}[A-Z]?$"),
                    },
                )
            merge_and_save_building_nodes("Mandeville", mv_nodes)
