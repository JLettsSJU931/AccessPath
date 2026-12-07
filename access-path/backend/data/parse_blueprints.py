import os
import re
import json
import pymupdf
import Quartz
import Vision
from Foundation import NSURL

RAW_DIR = "backend/data/raw_pdfs"
OUT_DIR = "backend/data/processed"
os.makedirs(OUT_DIR, exist_ok=True)

def ocr_tile_vision(image_path: str) -> list[tuple[str, float, float]]:
    url = NSURL.fileURLWithPath_(os.path.abspath(image_path))
    source = Quartz.CGImageSourceCreateWithURL(url, None)
    cg_image = Quartz.CGImageSourceCreateImageAtIndex(source, 0, None)

    request = Vision.VNRecognizeTextRequest.alloc().init()
    request.setRecognitionLevel_(Vision.VNRequestTextRecognitionLevelAccurate)
    request.setUsesLanguageCorrection_(False)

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
    """Fast exact extraction for CAD PDFs with embedded vector room labels (e.g., Barbelin)."""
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
            node_id = f"{building.lower()}_f{floor_num}_{clean}"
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

def parse_ocr_pdf(pdf_filename: str, building: str, floor_patterns: dict[int, tuple[int, str]]) -> list[dict]:
    """Tiled 400 DPI Apple Vision OCR for CAD-stroke PDFs (Merion, Mandeville, Bellarmine)."""
    pdf_path = os.path.join(RAW_DIR, pdf_filename)
    doc = pymupdf.open(pdf_path)
    extracted_nodes = []
    cols, rows, overlap = 3, 2, 0.15

    for page_idx, (floor_num, pattern) in floor_patterns.items():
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
                page.get_pixmap(dpi=400, clip=clip).save(tmp_tile)
                detections = ocr_tile_vision(tmp_tile)
                os.remove(tmp_tile)

                for raw_text, tx, ty in detections:
                    for token in raw_text.split():
                        clean = re.sub(r"[^A-Z0-9]", "", token.upper())
                        if re.match(pattern, clean):
                            node_id = f"{building.lower()}_f{floor_num}_{clean}"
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

def save_building_nodes(building: str, nodes: list[dict]):
    nodes.sort(key=lambda n: (n["floor"], n["id"]))
    out_json = os.path.join(OUT_DIR, f"{building.lower()}_nodes.json")
    with open(out_json, "w") as f:
        json.dump(nodes, f, indent=2)
    print(f"Saved {len(nodes)} total nodes for {building} -> {out_json}")

if __name__ == "__main__":
    # 1. Barbelin Hall (Vector PDF: Ground=0, 1st=1, 2nd=2, Mezzanine=3, 3rd=4)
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
    save_building_nodes("Barbelin", barbelin_nodes)

    # 2. Bellarmine Hall (OCR PDF: Ground=0, 1st=1)
    bellarmine_nodes = []
    bellarmine_nodes.extend(parse_ocr_pdf("Bellarmine_FloorPlan_Ground.pdf", "Bellarmine", {0: (0, r"^(G|0)\d{2}[A-Z]?$")}))
    bellarmine_nodes.extend(parse_ocr_pdf("Bellarmine_FloorPlan_01.pdf", "Bellarmine", {0: (1, r"^1\d{2}[A-Z]?$")}))
    save_building_nodes("Bellarmine", bellarmine_nodes)
