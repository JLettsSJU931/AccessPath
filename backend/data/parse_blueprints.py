import os
import re
import json
import pymupdf  # replaces deprecated fitz import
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

def parse_pdf_pages(pdf_filename: str, building: str, floor_map: dict[int, int]) -> list[dict]:
    pdf_path = os.path.join(RAW_DIR, pdf_filename)
    doc = pymupdf.open(pdf_path)
    extracted_nodes = []

    # 3 columns x 2 rows with 15% overlap so rooms on tile borders aren't split
    cols, rows, overlap = 3, 2, 0.15

    for page_idx, floor_num in floor_map.items():
        page = doc.load_page(page_idx)
        rect = page.rect

        # Save clean 150 DPI full-floor PNG for the React Native Expo frontend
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
                        # Enforce first digit matches floor_num (0=Basement, 1=1st, 2=2nd, 3=3rd)
                        if re.match(rf"^{floor_num}\d{{2}}[A-Z]?$", clean):
                            node_id = f"{building.lower()}_f{floor_num}_{clean}"
                            if node_id in seen_ids:
                                continue
                            seen_ids.add(node_id)

                            # Map tile-relative coordinate back to full-page 0-1000 canvas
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
    merion_nodes = parse_pdf_pages("Merion_Combined Floor Plans.pdf", "Merion", {0: 0, 1: 1, 2: 2, 3: 3})
    save_building_nodes("Merion", merion_nodes)

    mandeville_nodes = []
    mandeville_nodes.extend(parse_pdf_pages("Mandeville_01.pdf", "Mandeville", {0: 1}))
    mandeville_nodes.extend(parse_pdf_pages("Mandeville_02.pdf", "Mandeville", {0: 2}))
    mandeville_nodes.extend(parse_pdf_pages("Mandeville_03.pdf", "Mandeville", {0: 3}))
    save_building_nodes("Mandeville", mandeville_nodes)
