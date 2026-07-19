import json
import re
import shutil
import zipfile
from io import BytesIO
from pathlib import Path
from typing import Optional
from services.checklist_service import ChecklistService
import xml.etree.ElementTree as ET


ROOT = Path(__file__).resolve().parent
SCHEMA_DIR = ROOT / "data" / "checklists"
TEMPLATE_DIR = ROOT / "data" / "unfilled"
WORKBOOK_DIR = ROOT / "workbooks"
VISUAL_DIR = ROOT / "static" / "checklist_visuals"

NS = {
    "a": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
    "pr": "http://schemas.openxmlformats.org/package/2006/relationships",
    "xdr": "http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing",
    "ad": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
}

FIELD_TYPE_MAP = {
    "Text": "text",
    "Number": "number",
    "Timestamp": "datetime-local",
    "Hours": "number",
    "Date": "date",
    "OK/NOT OK": "select",
    "OK / NOT OK": "select",
    "OK/NOK": "select",
    "OK / NOK": "select",
    "OK / NOT OK / NA": "select",
    "OK/NOT OK/NA": "select",
    "YES / NO / NA": "select",
    "YES/NO/NA": "select",
    "DONE / NOT DONE / NA": "select",
    "DONE/NOT DONE/NA": "select",
    "A/B/C": "select",
}

SELECT_OPTION_MAP = {
    "YES/NO": ["", "YES", "NO"],
    "YES/NO/NA": ["", "YES", "NO", "NA"],
    "YES / NO / NA": ["", "YES", "NO", "NA"],
    "ON/OFF": ["", "ON", "OFF"],
    "DONE / NOT DONE": ["", "DONE", "NOT DONE"],
    "DONE/NOT DONE": ["", "DONE", "NOT DONE"],
    "DONE / NOT DONE / NA": ["", "DONE", "NOT DONE", "NA"],
    "DONE/NOT DONE/NA": ["", "DONE", "NOT DONE", "NA"],
    "OK / NOT OK": ["", "OK", "NOT OK"],
    "OK/NOT OK": ["", "OK", "NOT OK"],
    "OK/NOK": ["", "OK", "NOT OK"],
    "OK / NOK": ["", "OK", "NOT OK"],
    "OK / NOT OK / NA": ["", "OK", "NOT OK", "NA"],
    "OK/NOT OK/NA": ["", "OK", "NOT OK", "NA"],
    "A/B/C": ["", "A", "B", "C"],
}

SIDE_LABEL_ORDER = {"RH": 0, "LH": 1}


def slugify(value: str) -> str:
    value = re.sub(r"[^a-z0-9]+", "_", value.lower()).strip("_")
    return value or "field"


def col_to_index(cell_ref: str) -> int:
    letters = "".join(ch for ch in cell_ref if ch.isalpha())
    total = 0
    for letter in letters:
        total = total * 26 + (ord(letter.upper()) - 64)
    return total - 1


def read_workbook_sheets(path: Path) -> list[tuple[str, list[list[str]]]]:
    with zipfile.ZipFile(path) as archive:
        shared_strings = []
        if "xl/sharedStrings.xml" in archive.namelist():
            root = ET.fromstring(archive.read("xl/sharedStrings.xml"))
            for si in root.findall("a:si", NS):
                shared_strings.append("".join(node.text or "" for node in si.findall(".//a:t", NS)))

        workbook = ET.fromstring(archive.read("xl/workbook.xml"))
        rels = ET.fromstring(archive.read("xl/_rels/workbook.xml.rels"))
        rel_map = {rel.attrib["Id"]: rel.attrib["Target"] for rel in rels.findall("pr:Relationship", NS)}
        sheets = []

        for sheet in workbook.findall("a:sheets/a:sheet", NS):
            sheet_name = sheet.attrib["name"]
            target = rel_map[sheet.attrib["{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"]]
            sheet_root = ET.fromstring(archive.read(f"xl/{target}"))
            rows = []
            max_col = 0

            for row in sheet_root.findall("a:sheetData/a:row", NS):
                values = {}
                for cell in row.findall("a:c", NS):
                    idx = col_to_index(cell.attrib.get("r", ""))
                    max_col = max(max_col, idx + 1)
                    value_type = cell.attrib.get("t")
                    value = ""
                    node = cell.find("a:v", NS)
                    inline = cell.find("a:is", NS)

                    if value_type == "s" and node is not None:
                        value = shared_strings[int(node.text)]
                    elif value_type == "inlineStr" and inline is not None:
                        value = "".join(part.text or "" for part in inline.findall(".//a:t", NS))
                    elif node is not None and node.text is not None:
                        value = node.text

                    values[idx] = value

                if values:
                    rows.append([values.get(i, "").strip() for i in range(max_col)])

            sheets.append((sheet_name, rows))

        return sheets


def last_non_empty(row: list[str]) -> str:
    for value in reversed(row):
        if value.strip():
            return value.strip()
    return ""


def extract_declared_answer_type(row: list[str]) -> str:
    for value in reversed(row):
        candidate = value.strip()
        if not candidate:
            continue
        if candidate in FIELD_TYPE_MAP or candidate in SELECT_OPTION_MAP:
            return candidate
    return ""


def row_text(row: list[str]) -> str:
    return " ".join(cell.strip() for cell in row if cell.strip())


def normalize_text(value: str) -> str:
    return " ".join(value.upper().split())


def count_checklist_items(payload: dict) -> int:
    return sum(len(section["items"]) for section in payload.get("sections", []))


def find_row_index(rows: list[list[str]], predicate) -> int | None:
    for index, row in enumerate(rows):
        if predicate(row):
            return index
    return None


def numeric_density(rows: list[list[str]], column_index: int, start_index: int, end_index: int | None = None) -> int:
    score = 0
    slice_rows = rows[start_index:end_index] if end_index is not None else rows[start_index:]
    for row in slice_rows:
        if column_index < len(row) and row[column_index].strip().isdigit():
            score += 1
    return score


def detect_category(path: Path) -> str:
    if path.parent == ROOT:
        return ROOT.name
    if path.parent == WORKBOOK_DIR:
        return WORKBOOK_DIR.name
    return path.parent.name


def make_field(field_id: str, label: str, answer_type: str, required: bool = True) -> dict:
    answer_type = answer_type.strip() or "Text"
    field = {
        "id": field_id,
        "label": label.strip(),
        "answer_type": answer_type,
        "input_type": FIELD_TYPE_MAP.get(answer_type, "text"),
        "required": required,
    }
    if answer_type in SELECT_OPTION_MAP:
        field["input_type"] = "select"
        field["options"] = SELECT_OPTION_MAP[answer_type]
    return field


def make_checklist_item(
    field_id: str,
    serial_no: str,
    item: str,
    question: str,
    answer_type: str,
    specified_value: str = "",
) -> dict:
    field = make_field(field_id, question, answer_type)
    payload = {
        "id": field["id"],
        "serial_no": serial_no,
        "item": item,
        "question": question,
        "answer_type": field["answer_type"],
        "input_type": field["input_type"],
        "options": field.get("options", []),
        "required": True,
    }
    if specified_value:
        payload["specified_value"] = specified_value
    return payload


<<<<<<< HEAD
def side_label_from_spec(specified_value: str) -> str:
    normalized = normalize_text(specified_value)
    if normalized.startswith("RH SIDE") or normalized.startswith("RH "):
        return "RH"
    if normalized.startswith("LH SIDE") or normalized.startswith("LH "):
        return "LH"
    return ""


def is_side_ok_nok_group(specified_values: list[str]) -> bool:
    labels = {side_label_from_spec(value) for value in specified_values}
    return {"RH", "LH"}.issubset(labels)


def make_side_ok_nok_item(
    field_id: str,
    serial_no: str,
    question: str,
    specified_values: list[str],
) -> dict:
    sides = []
    for specified_value in sorted(specified_values, key=lambda value: SIDE_LABEL_ORDER.get(side_label_from_spec(value), 99)):
        label = side_label_from_spec(specified_value)
        if not label:
            continue
        sides.append(
            {
                "id": label.lower(),
                "label": label,
                "specified_value": f"{label} OK",
                "answer_type": "OK/NOK",
                "input_type": "select",
                "options": SELECT_OPTION_MAP["OK/NOK"],
                "required": True,
            }
        )

    payload = make_checklist_item(
        field_id,
        serial_no,
        "RH OK / LH OK",
        question,
        "SIDE_OK_NOK",
        "RH OK | LH OK",
    )
    payload["input_type"] = "side_select"
    payload["side_answers"] = sides
    payload["options"] = []
    return payload
=======
def unique_field_id(label: str, used_ids: set[str], prefix: str = "") -> str:
    base = slugify(f"{prefix}_{label}" if prefix else label) or "field"
    candidate = base
    counter = 2
    while candidate in used_ids:
        candidate = f"{base}_{counter}"
        counter += 1
    used_ids.add(candidate)
    return candidate


def normalized_workbook_slug(path: Path) -> str:
    stem = path.stem.strip()
    if detect_category(path).startswith("1. EP6 FPA"):
        stem = re.sub(r"\d+$", "", stem).strip()
    return slugify(stem)


def _marker(anchor: ET.Element, name: str) -> dict:
    node = anchor.find(f"xdr:{name}", NS)
    if node is None:
        return {"col": 0, "row": 0, "colOff": 0, "rowOff": 0}
    return {
        "col": int(node.findtext("xdr:col", "0", NS)),
        "row": int(node.findtext("xdr:row", "0", NS)),
        "colOff": int(node.findtext("xdr:colOff", "0", NS)),
        "rowOff": int(node.findtext("xdr:rowOff", "0", NS)),
    }


def _xfrm_bounds(anchor: ET.Element) -> Optional[dict]:
    xfrm = anchor.find(".//ad:xfrm", NS)
    if xfrm is None:
        return None
    off = xfrm.find("ad:off", NS)
    ext = xfrm.find("ad:ext", NS)
    if off is None or ext is None:
        return None
    return {
        "x": int(off.attrib.get("x", "0")),
        "y": int(off.attrib.get("y", "0")),
        "cx": int(ext.attrib.get("cx", "0")),
        "cy": int(ext.attrib.get("cy", "0")),
    }


def _overlaps(a: dict, b: dict) -> bool:
    return (
        a["x"] < b["x"] + b["cx"]
        and a["x"] + a["cx"] > b["x"]
        and a["y"] < b["y"] + b["cy"]
        and a["y"] + a["cy"] > b["y"]
    )


def extract_visual_images_with_shapes(path: Path, slug: str, visual_col: int) -> dict[int, str]:
    """Extract pictures from the visual column and burn Excel oval annotations into them."""
    from PIL import Image, ImageDraw

    output_dir = VISUAL_DIR / slug
    image_by_row: dict[int, str] = {}
    visual_col_zero = visual_col - 1

    with zipfile.ZipFile(path) as archive:
        drawing_names = [name for name in archive.namelist() if name.startswith("xl/drawings/drawing") and name.endswith(".xml")]
        if not drawing_names:
            return image_by_row

        output_dir.mkdir(parents=True, exist_ok=True)
        image_index = 1
        for drawing_name in drawing_names:
            rels_name = drawing_name.replace("xl/drawings/", "xl/drawings/_rels/") + ".rels"
            rel_map = {}
            if rels_name in archive.namelist():
                rels_root = ET.fromstring(archive.read(rels_name))
                rel_map = {rel.attrib["Id"]: rel.attrib["Target"] for rel in rels_root.findall("pr:Relationship", NS)}

            root = ET.fromstring(archive.read(drawing_name))
            pictures = []
            shapes = []

            def shape_color(shape: ET.Element) -> str:
                line_color = shape.find(".//ad:ln/ad:solidFill/ad:srgbClr", NS)
                if line_color is not None:
                    return "#" + line_color.attrib.get("val", "00B050")
                fill_color = shape.find(".//ad:solidFill/ad:srgbClr", NS)
                if fill_color is not None:
                    return "#" + fill_color.attrib.get("val", "00B050")
                return "#00B050"

            for anchor in root.findall("xdr:twoCellAnchor", NS):
                start = _marker(anchor, "from")
                end = _marker(anchor, "to")
                bounds = _xfrm_bounds(anchor)
                pic = anchor.find("xdr:pic", NS)
                shape = anchor.find("xdr:sp", NS)

                if pic is not None:
                    embed = pic.find(".//ad:blip", NS)
                    rel_id = embed.attrib.get(f"{{{NS['r']}}}embed") if embed is not None else None
                    target = rel_map.get(rel_id)
                    if not target:
                        continue
                    media_path = "xl/" + target.lstrip("../")
                    pictures.append({"start": start, "end": end, "bounds": bounds, "media_path": media_path})
                elif shape is not None:
                    preset = shape.find(".//ad:prstGeom", NS)
                    geometry = preset.attrib.get("prst") if preset is not None else ""
                    if geometry not in {"ellipse", "rect", "roundRect", "diamond"} or bounds is None:
                        continue
                    width_node = shape.find(".//ad:ln", NS)
                    shapes.append({
                        "start": start,
                        "end": end,
                        "bounds": bounds,
                        "geometry": geometry,
                        "color": shape_color(shape),
                        "width": max(2, round(int(width_node.attrib.get("w", "57150")) / 19050)) if width_node is not None else 3,
                    })

            for picture in pictures:
                if picture["start"]["col"] != visual_col_zero:
                    continue
                if picture["media_path"] not in archive.namelist():
                    continue

                image = Image.open(BytesIO(archive.read(picture["media_path"]))).convert("RGBA")
                pic_bounds = picture["bounds"]
                if pic_bounds:
                    draw = ImageDraw.Draw(image)
                    for shape in shapes:
                        if not _overlaps(shape["bounds"], pic_bounds):
                            continue
                        shape_bounds = shape["bounds"]
                        left = (shape_bounds["x"] - pic_bounds["x"]) / pic_bounds["cx"] * image.width
                        top = (shape_bounds["y"] - pic_bounds["y"]) / pic_bounds["cy"] * image.height
                        right = left + shape_bounds["cx"] / pic_bounds["cx"] * image.width
                        bottom = top + shape_bounds["cy"] / pic_bounds["cy"] * image.height
                        box = [left, top, right, bottom]
                        if shape["geometry"] == "ellipse":
                            draw.ellipse(box, outline=shape["color"], width=shape["width"])
                        elif shape["geometry"] == "diamond":
                            center_x = (left + right) / 2
                            center_y = (top + bottom) / 2
                            draw.polygon(
                                [(center_x, top), (right, center_y), (center_x, bottom), (left, center_y)],
                                outline=shape["color"],
                            )
                        elif shape["geometry"] == "roundRect":
                            radius = max(4, int(min(right - left, bottom - top) * 0.18))
                            draw.rounded_rectangle(box, radius=radius, outline=shape["color"], width=shape["width"])
                        else:
                            draw.rectangle(box, outline=shape["color"], width=shape["width"])

                extension = Path(picture["media_path"]).suffix or ".png"
                row_number = picture["start"]["row"] + 1
                filename = f"row_{row_number}_col_{visual_col}_{image_index}{extension}"
                target = output_dir / filename
                image.convert("RGB").save(target)
                image_by_row[row_number] = f"/static/checklist_visuals/{slug}/{filename}"
                image_index += 1

    return image_by_row
>>>>>>> 630d398a76bf63b4cad802fe76af1d6428f1fa40


def append_unique_note(notes: list[list[str]], seen_notes: set[str], cells: list[str]) -> None:
    formatted = [format_note_text(cell) for cell in cells if cell.strip()]
    if not formatted:
        return
    current_key = note_key(formatted)
    if current_key not in seen_notes:
        notes.append(formatted)
        seen_notes.add(current_key)


def is_footer_row(row: list[str]) -> bool:
    normalized = normalize_text(row_text(row))
    footer_markers = (
        "CREATED BY",
        "PREPARED BY",
        "CHECKED BY",
        "APPROVED BY",
        "FORMAT NO",
        "FORMAT & REV",
    )
    return any(marker in normalized for marker in footer_markers)


def infer_metadata_type(label: str, explicit_type: str) -> str:
    normalized = label.strip().upper()
    if normalized == "DATE":
        return "Date"
    if explicit_type in FIELD_TYPE_MAP or explicit_type in SELECT_OPTION_MAP:
        return explicit_type
    return "Text"


def infer_response_type(specified_value: str, in_poka_yoke: bool = False) -> str:
    normalized = " ".join(specified_value.upper().split())
    def normalize_slashes(value: str) -> str:
        return value.replace(" / ", "/").replace("/ ", "/").replace(" /", "/")

    normalized_slash = normalize_slashes(normalized)
    if normalized in SELECT_OPTION_MAP:
        return normalized
    if normalized_slash in SELECT_OPTION_MAP:
        return normalized_slash
    if normalized in FIELD_TYPE_MAP:
        return normalized
    if normalized_slash in FIELD_TYPE_MAP:
        return normalized_slash
    for option_key in SELECT_OPTION_MAP:
        if option_key in normalized:
            return option_key
        if normalize_slashes(option_key) in normalized_slash:
            return option_key
    for field_key in FIELD_TYPE_MAP:
        if field_key.upper() in normalized:
            return field_key
    if in_poka_yoke:
        return "OK / NOT OK"
    if re.fullmatch(r"-?\d+(?:\.\d+)?", normalized):
        return "Number"
    return "Text"


def parse_validation_rule(specified_value: str, answer_hint: str = "") -> dict:
    text = " ".join(str(specified_value or "").replace(",", "").split())
    hint = normalize_text(str(answer_hint or ""))
    normalized = normalize_text(text)
    if not text or hint in {"TEXT", "DATE", "TIMESTAMP"}:
        return {}

    range_match = re.search(r"(-?\d+(?:\.\d+)?)\s*(?:TO|-)\s*(-?\d+(?:\.\d+)?)", text, re.IGNORECASE)
    if range_match:
        low = float(range_match.group(1))
        high = float(range_match.group(2))
        return {"type": "range", "min": min(low, high), "max": max(low, high)}

    plus_minus_match = re.search(r"(-?\d+(?:\.\d+)?)\s*(?:±|\+/-|\+-)\s*(\d+(?:\.\d+)?)", text, re.IGNORECASE)
    if plus_minus_match:
        base = float(plus_minus_match.group(1))
        tolerance = float(plus_minus_match.group(2))
        return {"type": "range", "min": base - tolerance, "max": base + tolerance}

    upper_match = re.search(r"(?:≤|<=|MAX\.?|MAXIMUM)\s*\.?\s*(-?\d+(?:\.\d+)?)|(-?\d+(?:\.\d+)?)\s*(?:MAX\.?|MAXIMUM)", text, re.IGNORECASE)
    if upper_match:
        value = float(next(group for group in upper_match.groups() if group))
        return {"type": "max", "max": value}

    lower_match = re.search(r"(?:≥|>=|MIN\.?|MINIMUM)\s*\.?\s*(-?\d+(?:\.\d+)?)|(-?\d+(?:\.\d+)?)\s*(?:MIN\.?|MINIMUM)", text, re.IGNORECASE)
    if lower_match:
        value = float(next(group for group in lower_match.groups() if group))
        return {"type": "min", "min": value}

    if re.fullmatch(r"-?\d+(?:\.\d+)?", text):
        return {"type": "exact_number", "value": float(text)}

    if normalized in {"OK", "NOT OK", "YES", "NO", "DONE", "NOT DONE", "NA", "N/A", "A", "B", "C"}:
        return {"type": "exact_text", "value": normalized}

    return {}


def is_probable_spec_value(value: str) -> bool:
    normalized = normalize_text(value)
    if not normalized:
        return False
    if normalized in SELECT_OPTION_MAP or normalized in FIELD_TYPE_MAP:
        return True
    if normalized == "NA" or normalized == "N/A":
        return True
    if "OK/NOK" in normalized or "OK / NOK" in normalized:
        return True
    if "BAR" in normalized or "NM" in normalized:
        return True
    if normalized.startswith("LH SIDE") or normalized.startswith("RH SIDE"):
        return True
    if normalized.startswith("OK CONDITION") or normalized.startswith("NOT OK CONDITION"):
        return True
    return False


def is_strict_spec_value(value: str) -> bool:
    if not value or "\n" in value:
        return False
    normalized = normalize_text(value)
    if len(normalized) > 60:
        return False
    if normalized in SELECT_OPTION_MAP or normalized in FIELD_TYPE_MAP:
        return True
    if normalized in {"NA", "N/A", "OK/NOK", "OK / NOK", "ON", "OFF", "OK", "NOT OK", "YES", "NO", "A", "B", "C"}:
        return True
    if any(token in normalized for token in ["OK / NOT OK", "OK/NOT OK", "DONE / NOT DONE", "DONE/NOT DONE", "YES/NO", "YES / NO", "ON/OFF", "A/B/C"]):
        return True
    if re.search(r"\d", normalized) and any(unit in normalized for unit in ["BAR", "NM", "PSI", "KPA", "RPM", "MM", "CM", "M", "V", "A", "DEG"]):
        return True
    if normalized.startswith("LH SIDE") or normalized.startswith("RH SIDE"):
        return True
    return False


def is_probable_measurement_spec(value: str) -> bool:
    normalized = normalize_text(value)
    if not normalized:
        return False
    if not re.search(r"\d", normalized):
        return False
    return any(unit in normalized for unit in ["BAR", "NM", "PSI", "KPA", "RPM", "MM", "CM", "M", "V", "A", "DEG"])


def is_setup_trailing_note(value: str) -> bool:
    normalized = normalize_text(value)
    return "CONDITION" in normalized and "REACTIVITY RULE" in normalized


def setup_trailing_note_key(value: str) -> str:
    normalized = normalize_text(value)
    normalized = normalized.replace("AT WHICH", "AT")
    normalized = normalized.replace("CHECK LIST IS BEING CARRIED OUT", "CHECK LIST IS BEING CARRIED OUT")
    normalized = re.sub(r"[^A-Z0-9]+", " ", normalized)
    return normalized.strip()


def note_key(cells: list[str]) -> str:
    normalized_cells = [normalize_text(cell) for cell in cells if cell.strip()]
    return " | ".join(normalized_cells)


def format_note_text(value: str) -> str:
    text = value.replace("\r\n", "\n").replace("\r", "\n").strip()
    if not text:
        return text

    text = re.sub(r"[ \t]+\n", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)

    marker_patterns = [
        r"(?<!\n)[ \t]+([A-Ca-c]\)\s*)",
        r"(?<!\n)[ \t]+([1-9][\]\)]\s*)",
        r"(?<!\n)[ \t]+(\([0-9][a-zA-Z]\)\s*)",
    ]
    for pattern in marker_patterns:
        text = re.sub(pattern, r"\n\1", text)

    text = re.sub(r"\n([A-Ca-c]\)\s*)", r"\n\1", text)
    text = re.sub(r"\n([1-9][\]\)]\s*)", r"\n\1", text)
    text = re.sub(r"\n(\([0-9][a-zA-Z]\)\s*)", r"\n\1", text)
    text = re.sub(r"[ \t]{2,}", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def build_standard_category_payload(path: Path, sheet_name: str, rows: list[list[str]]) -> tuple[dict, dict]:
    title = rows[0][0].strip()
    slug = slugify(path.stem)
    category_name = detect_category(path)

    metadata_fields = []
    section_start_index = len(rows)
    metadata_types = {"Text", "Number", "Timestamp", "Hours", "Date", *SELECT_OPTION_MAP.keys()}

    for index, row in enumerate(rows[1:], start=1):
        first = row[0].strip() if len(row) > 0 else ""
        label = row[3].strip() if len(row) > 3 else ""
        answer_type = extract_declared_answer_type(row)

        if first and "ACTIVITY" in first.upper():
            section_start_index = index
            break

        if label and answer_type in metadata_types:
            metadata_fields.append(make_field(slugify(label), label, answer_type))

    sections = []
    closing_fields = []
    notes = []
    seen_trailing_notes = set()
    current_section = None
    item_index = 1

    for row in rows[section_start_index:]:
        first = row[0].strip() if len(row) > 0 else ""
        item = row[1].strip() if len(row) > 1 else ""
        question = row[2].strip() if len(row) > 2 else ""
        answer_type = extract_declared_answer_type(row)
        normalized_first = normalize_text(first)

        if is_footer_row(row):
            continue

        is_section_header = bool(
            first
            and normalized_first.startswith(("OFFLINE ACTIVITY", "ONLINE ACTIVITY", "ON LINE ACTIVITY"))
            and not question
            and answer_type != "OK/NOT OK"
        )
        if is_section_header:
            current_section = {"title": " ".join(first.split()), "items": []}
            sections.append(current_section)
            continue

        if answer_type == "OK/NOT OK" and question:
            if current_section is None:
                current_section = {"title": "Checklist Items", "items": []}
                sections.append(current_section)
            current_section["items"].append(make_checklist_item(f"activity_{item_index:02d}", first, item, question, answer_type))
            item_index += 1
            continue

        if answer_type in {"Timestamp", "Hours", "Text", "Number", "Date"} and question:
            closing_fields.append(make_field(slugify(question), question, answer_type))
            continue

        if first and is_setup_trailing_note(first):
            normalized_note = setup_trailing_note_key(first)
            if normalized_note not in seen_trailing_notes:
                notes.append([first])
                seen_trailing_notes.add(normalized_note)
            continue

        if question and current_section is not None and any(entry["id"].startswith("activity_") for entry in current_section["items"]):
            previous_item = current_section["items"][-1] if current_section["items"] else None
            if previous_item and previous_item.get("answer_type") == "OK/NOT OK" and not first:
                current_section["items"].append(make_checklist_item(f"activity_{item_index:02d}", first, item, question, "OK/NOT OK"))
                item_index += 1
                continue

        if any(cell.strip() for cell in row):
            notes.append([format_note_text(cell.strip()) for cell in row if cell.strip()])

    schema = {
        "slug": slug,
        "title": title,
        "category": category_name,
        "machine_type": sheet_name,
        "source_workbook": path.name,
        "source_sheet": sheet_name,
        "metadata_fields": metadata_fields,
        "sections": sections,
        "closing_fields": closing_fields,
        "notes": notes,
    }

    unfilled = {
        "checklist_type": slug,
        "category": category_name,
        "machine_type": sheet_name,
        "title": title,
        "source_workbook": path.name,
        "metadata": {field["id"]: "" for field in metadata_fields},
        "sections": [
            {
                "title": section["title"],
                "items": [
                    {
                        "id": entry["id"],
                        "serial_no": entry["serial_no"],
                        "item": entry["item"],
                        "question": entry["question"],
                        "answer_type": entry["answer_type"],
                        "value": "",
                    }
                    for entry in section["items"]
                ],
            }
            for section in sections
        ],
        "summary": {field["id"]: "" for field in closing_fields},
    }

    return schema, unfilled


def build_first_last_piece_payload(path: Path, sheet_name: str) -> tuple[dict, dict]:
    import openpyxl

    wb = openpyxl.load_workbook(path, data_only=True)
    ws = wb[sheet_name]
    slug = slugify(path.stem)
    category_name = detect_category(path)
    title = next(
        (
            str(cell.value).strip()
            for row in ws.iter_rows(min_row=1, max_row=min(ws.max_row, 4))
            for cell in row
            if cell.value and "FIRST" in str(cell.value).upper()
        ),
        "",
    )

    header_row = None
    header_map = {}
    for row_index in range(1, ws.max_row + 1):
        values = {
            col_index: normalize_text(str(ws.cell(row_index, col_index).value or ""))
            for col_index in range(1, ws.max_column + 1)
        }
        if any("VISUAL INSPECTION" in value for value in values.values()) and any(
            "CHARACTERISTIC" in value or "CHARACTERSTIC" in value for value in values.values()
        ):
            header_row = row_index
            header_map = values
            break

    if header_row is None:
        raise ValueError(f"Unable to locate first/last piece table header: {path}")

    def compact_header(value: str) -> str:
        return re.sub(r"[^A-Z0-9]+", "", normalize_text(value))

    def find_col(*needles: str, default: int | None = None) -> int | None:
        compact_needles = [compact_header(needle) for needle in needles]
        for col_index, value in header_map.items():
            compact_value = compact_header(value)
            if any(needle in value or compact_needle in compact_value for needle, compact_needle in zip(needles, compact_needles)):
                return col_index
        return default

    serial_col = find_col("SR.NO", "SR.NO.", "SR. NO.", "S.NO", "S.NO.", "S. NO.", default=1)
    station_col = find_col("STATION", default=None)
    characteristic_col = find_col("CHARACTERISTIC", "CHARACTERSTICS", "CHARACTERISTICS", default=4)
    model_col = find_col("MODEL", default=None)
    specification_col = find_col("SPECIFICATION", default=6)
    critical_col = find_col("CRITICAL PARAMETERS", "CRITICAL PARAMETERES", "SPECIAL CHARA", default=7)
    visual_col = find_col("VISUAL INSPECTION", default=8)
    method_col = find_col("MEASUREMENT METHOD", default=9)
    answer_col = find_col("SPECIFIED VALUE", "SPECIFIED VALUE:", default=10)
    if model_col is None and ws.max_column <= 12 and 5 <= ws.max_column and not str(ws.cell(header_row, 5).value or "").strip():
        model_col = 5

    column_labels = {
        "serial_no": "Sr. No.",
        "station": str(ws.cell(header_row, station_col).value or "Station").strip() if station_col else "Station",
        "characteristic": str(ws.cell(header_row, characteristic_col).value or "Characteristic").strip() if characteristic_col else "Characteristic",
        "model": str(ws.cell(header_row, model_col).value or "Model").strip() if model_col else "Model",
        "specification": str(ws.cell(header_row, specification_col).value or "Specification").strip() if specification_col else "Specification",
        "critical_parameter": str(ws.cell(header_row, critical_col).value or "Critical Parameters").strip() if critical_col else "Critical Parameters",
        "visual": str(ws.cell(header_row, visual_col).value or "Visual Inspection").strip() if visual_col else "Visual Inspection",
        "measurement_method": str(ws.cell(header_row, method_col).value or "Measurement Method").strip() if method_col else "Measurement Method",
        "answer": str(ws.cell(header_row, answer_col).value or "Answer").strip().rstrip(":") if answer_col else "Answer",
    }

    image_by_row = extract_visual_images_with_shapes(path, slug, visual_col) if visual_col else {}
    if not image_by_row:
        visual_slug_dir = VISUAL_DIR / slug
        if getattr(ws, "_images", None):
            visual_slug_dir.mkdir(parents=True, exist_ok=True)
        for image_index, image in enumerate(getattr(ws, "_images", []), start=1):
            anchor = getattr(image, "anchor", None)
            marker = getattr(anchor, "_from", None)
            if marker is None:
                continue
            row_number = marker.row + 1
            col_number = marker.col + 1
            if visual_col and col_number != visual_col:
                continue
            extension = Path(getattr(image, "path", "")).suffix or ".png"
            filename = f"row_{row_number}_col_{col_number}_{image_index}{extension}"
            target = visual_slug_dir / filename
            target.write_bytes(image._data())
            image_by_row[row_number] = f"/static/checklist_visuals/{slug}/{filename}"

    used_ids: set[str] = set()
    metadata_fields = []
    metadata_labels = {"MODEL", "SHIFT", "CONDITION", "DATE", "DEVICE"}
    for row_index in range(1, header_row):
        for col in range(1, ws.max_column):
            label = str(ws.cell(row_index, col).value or "").strip()
            answer_type = str(ws.cell(row_index, col + 1).value or "").strip()
            if normalize_text(label).rstrip(":-") in metadata_labels and answer_type:
                metadata_fields.append(make_field(unique_field_id(label.rstrip(":-"), used_ids), label.rstrip(":-"), infer_metadata_type(label, answer_type)))

    def append_closing_fields_from_row(row_index: int) -> None:
        field_type_keys = {normalize_text(key) for key in FIELD_TYPE_MAP} | {normalize_text(key) for key in SELECT_OPTION_MAP}
        non_empty = [
            (col, str(ws.cell(row_index, col).value or "").strip())
            for col in range(1, ws.max_column + 1)
            if str(ws.cell(row_index, col).value or "").strip()
        ]
        for pos, (_, label) in enumerate(non_empty):
            normalized_label = normalize_text(label)
            if normalized_label in field_type_keys:
                continue
            if normalized_label not in {"FINAL STATUS", "CHECKED BY OE", "APPROVED BY CC", "TIME"}:
                continue
            answer_type = ""
            if pos + 1 < len(non_empty):
                answer_type = non_empty[pos + 1][1]
            if normalize_text(answer_type) in {"CHECKED BY OE", "APPROVED BY CC"}:
                answer_type = "Text"
            if not answer_type:
                answer_type = "Text"
            closing_fields.append(
                make_field(unique_field_id(label, used_ids, "summary"), label, infer_metadata_type(label, answer_type), required=False)
            )

    notes = []
    closing_fields = []
    seen_notes = set()
    items = []
    last_station = ""
    last_characteristic = ""
    seen_condition_note = False
    for row_index in range(header_row + 1, ws.max_row + 1):
        row_values = [str(ws.cell(row_index, col).value or "").strip() for col in range(1, ws.max_column + 1)]
        if not any(row_values):
            continue
        normalized_row = normalize_text(" ".join(row_values))
        if "CONDITION FOR FIRST PIECE INSPECTION" in normalized_row or "REACTIVITY RULE" in normalized_row:
            seen_condition_note = True
            append_unique_note(notes, seen_notes, row_values)
            append_closing_fields_from_row(row_index)
            continue
        if seen_condition_note and any(marker in normalized_row for marker in ("CHECKED BY", "APPROVED BY", "FINAL STATUS", "NAME AND SIGN", "NAME & SIGN", "TIME")):
            append_closing_fields_from_row(row_index)
            continue
        if is_footer_row(row_values):
            continue

        serial_no = str(ws.cell(row_index, serial_col).value or "").strip() if serial_col else ""
        station = str(ws.cell(row_index, station_col).value or "").strip() if station_col else ""
        characteristic = str(ws.cell(row_index, characteristic_col).value or "").strip() if characteristic_col else ""
        model = str(ws.cell(row_index, model_col).value or "").strip() if model_col else ""
        specification = str(ws.cell(row_index, specification_col).value or "").strip() if specification_col else ""
        critical = str(ws.cell(row_index, critical_col).value or "").strip() if critical_col else ""
        method = str(ws.cell(row_index, method_col).value or "").strip() if method_col else ""
        answer_hint = str(ws.cell(row_index, answer_col).value or "").strip() if answer_col else ""

        if station:
            last_station = station
        if characteristic:
            last_characteristic = characteristic

        question_base = characteristic or last_characteristic
        if not question_base and not specification:
            continue
        question = f"{question_base} - {model}" if model and question_base else question_base or model
        answer_type = infer_response_type(answer_hint or specification)
        field_id = unique_field_id(question or f"row_{row_index}", used_ids, "activity")

        item = make_checklist_item(field_id, serial_no or str(len(items) + 1), last_station, question, answer_type, specification)
        item["source_row"] = row_index
        item["display_values"] = {
            "serial_no": serial_no,
            "station": last_station,
            "characteristic": question_base,
            "model": model,
            "specification": specification,
            "critical_parameter": critical,
            "measurement_method": method,
            "answer": answer_hint,
        }
        if model:
            item["model"] = model
        if critical:
            item["critical_parameter"] = critical
        if method:
            item["measurement_method"] = method
        if answer_hint:
            item["answer_hint"] = answer_hint
        validation_rule = parse_validation_rule(answer_hint if answer_hint and normalize_text(answer_hint) not in {"TEXT", "NUMBER"} else specification, answer_hint)
        if validation_rule:
            item["validation_rule"] = validation_rule
        if row_index in image_by_row:
            item["visual_path"] = image_by_row[row_index]
            item["display_values"]["visual"] = image_by_row[row_index]
        items.append(item)

    table_columns = []
    source_columns = [
        ("serial_no", serial_col),
        ("station", station_col),
        ("characteristic", characteristic_col),
        ("model", model_col),
        ("specification", specification_col),
        ("critical_parameter", critical_col),
        ("visual", visual_col),
        ("measurement_method", method_col),
    ]
    seen_source_cols = set()
    for key, source_col in sorted(
        ((key, source_col) for key, source_col in source_columns if source_col),
        key=lambda entry: entry[1],
    ):
        if source_col in seen_source_cols:
            continue
        seen_source_cols.add(source_col)
        column = {"key": key, "label": column_labels[key]}
        if key == "visual":
            column["type"] = "visual"
        table_columns.append(column)
    table_columns.append({"key": "answer", "label": column_labels["answer"], "type": "input"})
    sections = [{"title": "First and Last Piece Inspection", "table_columns": table_columns, "items": items}]
    schema = {
        "slug": slug,
        "title": title,
        "category": category_name,
        "machine_type": sheet_name,
        "source_workbook": path.name,
        "source_sheet": sheet_name,
        "metadata_fields": metadata_fields,
        "sections": sections,
        "closing_fields": closing_fields,
        "notes": notes,
    }
    unfilled = {
        "checklist_type": slug,
        "category": category_name,
        "machine_type": sheet_name,
        "title": title,
        "source_workbook": path.name,
        "metadata": {field["id"]: "" for field in metadata_fields},
        "sections": [
            {
                "title": section["title"],
                "items": [
                    {
                        "id": entry["id"],
                        "serial_no": entry["serial_no"],
                        "item": entry["item"],
                        "question": entry["question"],
                        "answer_type": entry["answer_type"],
                        "value": "",
                    }
                    for entry in section["items"]
                ],
            }
            for section in sections
        ],
        "summary": {field["id"]: "" for field in closing_fields},
    }
    return schema, unfilled


def build_startup_shift_payload(path: Path, sheet_name: str, rows: list[list[str]]) -> tuple[dict, dict]:
    title = next((cell.strip() for row in rows[:3] for cell in row if "CHECKLIST" in cell.upper()), rows[0][0].strip())
    slug = slugify(path.stem)
    category_name = detect_category(path)
    notes = []
    metadata_fields = []
    sections = []
    closing_fields = []
    used_field_ids = set()
    seen_notes = set()

    machine_name = next(
        (
            cell.strip()
            for row in rows[:4]
            for cell in row
            if "NAME OF MACHINE" in cell.upper() or "NAME OF MACHINE/STATION" in cell.upper()
        ),
        "",
    )
    if machine_name:
        machine_note = [format_note_text(machine_name)]
        notes.append(machine_note)
        seen_notes.add(note_key(machine_note))

    def unique_id(label: str, prefix: str = "") -> str:
        base = slugify(f"{prefix}_{label}" if prefix else label)
        candidate = base
        counter = 2
        while candidate in used_field_ids:
            candidate = f"{base}_{counter}"
            counter += 1
        used_field_ids.add(candidate)
        return candidate

    first_section_index = len(rows)
    for index, row in enumerate(rows[:10]):
        normalized_row = normalize_text(row_text(row))
        if (
            ("SHIFT START UP CHECK LIST" in normalized_row or "END OF SHIFT CHECK" in normalized_row)
            and first_section_index == len(rows)
        ):
            first_section_index = index

        normalized_cells = [normalize_text(cell) for cell in row]
        for label in ("SHIFT", "CONDITION", "DATE"):
            if label not in normalized_cells:
                continue
            answer_type = infer_metadata_type(label.title(), last_non_empty(row))
            field_id = unique_id(label.title())
            metadata_fields.append(make_field(field_id, label.title(), answer_type))
            break

    if first_section_index == len(rows):
        first_section_index = 0

    header_row_index = find_row_index(
        rows[first_section_index:],
        lambda row: "S.NO." in normalize_text(row_text(row))
        or "SR.NO." in normalize_text(row_text(row))
        or "SR.NO" in normalize_text(row_text(row)),
    )
    if header_row_index is not None:
        header_row_index += first_section_index
    else:
        header_row_index = first_section_index

    header_row = rows[header_row_index]
    normalized_header = [normalize_text(cell) for cell in header_row]

    activity_col = next((i for i, cell in enumerate(normalized_header) if "ACTIVITY" in cell), None)
    specified_col = next((i for i, cell in enumerate(normalized_header) if "SPECIFIED VALUE" in cell), None)
    serial_candidates = [i for i, cell in enumerate(normalized_header) if "S.NO" in cell or "SR.NO" in cell]

    if activity_col is None:
        activity_col = 1 if len(header_row) > 1 else 0
    if specified_col is None:
        specified_col = len(header_row) - 1
    if serial_candidates:
        serial_col = max(serial_candidates, key=lambda idx: numeric_density(rows, idx, header_row_index + 1))
    else:
        serial_col = max(0, activity_col - 1)

    current_section = None
    current_section_title = ""
    item_index = 1

    def is_section_heading(text: str) -> bool:
        return text.startswith("SHIFT START UP CHECK LIST") or text.startswith("END OF SHIFT CHECK")

    def is_trailing_instruction(text: str) -> bool:
        return text.startswith("A)CONDITION FOR START") or text.startswith("A) CONDITION FOR START")

    def is_machine_note(cells: list[str]) -> bool:
        return any("NAME OF MACHINE" in normalize_text(cell) or "NAME OF MACHINE/STATION" in normalize_text(cell) for cell in cells)

    def extract_question_and_spec(row: list[str]) -> tuple[str, list[str]]:
        non_empty = [(index, cell.strip()) for index, cell in enumerate(row) if cell.strip()]
        if not non_empty:
            return "", []

        spec_parts = [(index, value) for index, value in non_empty if index > activity_col and is_strict_spec_value(value)]
        spec_indexes = {index for index, _ in spec_parts}
        question_parts = [value for index, value in non_empty if index >= activity_col and index not in spec_indexes]
        question = " ".join(question_parts).strip()
        return question, [value for _, value in spec_parts]

    def extract_poka_yoke_data(row: list[str]) -> tuple[str, str, str]:
        item_label = row[activity_col].strip() if activity_col < len(row) else ""
        question_parts = [cell.strip() for index, cell in enumerate(row) if activity_col < index < specified_col and cell.strip()]
        question = "\n".join(question_parts).strip()
        specified_value = row[specified_col].strip() if specified_col is not None and specified_col < len(row) else ""
        return item_label, question, specified_value

    for index, row in enumerate(rows[first_section_index:], start=first_section_index):
        non_empty_cells = [cell.strip() for cell in row if cell.strip()]
        if not non_empty_cells:
            continue

        first_visible = non_empty_cells[0]
        normalized_first = normalize_text(first_visible)
        normalized_row = normalize_text(row_text(row))
        serial_value = row[serial_col].strip() if serial_col < len(row) else ""
        question, specified_values = extract_question_and_spec(row)
        item_label = ""

        if normalized_first in {"SHIFT", "CONDITION", "DATE", "S.NO."}:
            continue
        if ("S.NO" in normalized_row or "SR.NO" in normalized_row) and "ACTIVITY" in normalized_row:
            continue

        if is_section_heading(normalized_row):
            current_section_title = first_visible.replace("  ", " ").strip()
            current_section = {"title": current_section_title, "items": []}
            sections.append(current_section)
            continue

        if "POKA YOKE" in normalized_row and "VALIDATION METHOD" in normalized_row:
            poka_title = f"{current_section_title} - Poka Yoke Validation" if current_section_title else "Poka Yoke Validation"
            current_section = {"title": poka_title, "items": []}
            sections.append(current_section)
            continue

        if is_machine_note(non_empty_cells):
            continue

        if is_trailing_instruction(normalized_first):
            append_unique_note(notes, seen_notes, [first_visible])

        if normalize_text(first_visible).startswith("NAME & SIGN"):
            label_prefix = current_section_title or "Checklist"
            label = f"{label_prefix} - {first_visible}"
            closing_fields.append(make_field(unique_id(label, "summary"), label, "Text"))
            continue

        sign_cell = next((cell.strip() for cell in row if normalize_text(cell).startswith("NAME & SIGN")), "")
        if sign_cell:
            label_prefix = current_section_title or "Checklist"
            label = f"{label_prefix} - {sign_cell}"
            closing_fields.append(make_field(unique_id(label, "summary"), label, "Text"))
            continue

        if serial_value.isdigit():
            primary_spec = specified_values[0] if specified_values else ""
            next_row = rows[index + 1] if index + 1 < len(rows) else None
            if (
                next_row
                and serial_value == (next_row[serial_col].strip() if serial_col < len(next_row) else "")
                and len(question.split()) <= 4
                and is_probable_measurement_spec(primary_spec)
            ):
                next_question, next_specified_values = extract_question_and_spec(next_row)
                next_primary_spec = next_specified_values[0] if next_specified_values else ""
                next_response_type = infer_response_type(next_primary_spec)
                if next_question and next_response_type in SELECT_OPTION_MAP:
                    continue

            if current_section is None:
                current_section_title = "Checklist Items"
                current_section = {"title": current_section_title, "items": []}
                sections.append(current_section)

            if current_section and "POKA YOKE" in current_section["title"].upper():
                item_label, question, specified_value = extract_poka_yoke_data(row)
                response_type = infer_response_type(specified_value, True)
                current_section["items"].append(
                    make_checklist_item(
                        f"activity_{item_index:02d}",
                        serial_value,
                        item_label,
                        question,
                        response_type,
                        specified_value,
                    )
                )
                item_index += 1
                continue

            if not specified_values:
                response_type = infer_response_type("", False)
                current_section["items"].append(
                    make_checklist_item(
                        f"activity_{item_index:02d}",
                        serial_value,
                        item_label,
                        question,
                        response_type,
                        "",
                    )
                )
                item_index += 1
                continue

<<<<<<< HEAD
            if slug == "2_dlt" and serial_value in {"15", "4"} and is_side_ok_nok_group(specified_values):
                current_section["items"].append(
                    make_side_ok_nok_item(
                        f"activity_{item_index:02d}",
                        serial_value,
                        question,
                        specified_values,
                    )
                )
                item_index += len(specified_values)
                continue

=======
>>>>>>> 630d398a76bf63b4cad802fe76af1d6428f1fa40
            for specified_value in specified_values:
                response_type = infer_response_type(specified_value, False)
                part_label = specified_value if len(specified_values) > 1 else item_label
                current_section["items"].append(
                    make_checklist_item(
                        f"activity_{item_index:02d}",
                        serial_value,
                        part_label,
                        question,
                        response_type,
                        specified_value,
                    )
                )
                item_index += 1
            continue

        if (
            not serial_value
            and current_section is not None
            and current_section["items"]
            and specified_values
            and not question
        ):
            if len(specified_values) == 1:
                previous = current_section["items"][-1]
                specified_value = specified_values[0]
                if previous.get("specified_value"):
                    previous["specified_value"] = f"{previous['specified_value']} | {specified_value}"
                else:
                    previous["specified_value"] = specified_value

                updated_type = infer_response_type(previous["specified_value"], "POKA YOKE" in current_section["title"].upper())
                previous["answer_type"] = updated_type
                previous["input_type"] = FIELD_TYPE_MAP.get(updated_type, "text")
                if updated_type in SELECT_OPTION_MAP:
                    previous["input_type"] = "select"
                    previous["options"] = SELECT_OPTION_MAP[updated_type]
                elif "options" in previous:
                    previous["options"] = []
            continue

        if any(token in normalized_row for token in ["FORMAT NO.", "FORMAT & REV", "DATE"]) or "CONDITION FOR START" in normalized_row:
            append_unique_note(notes, seen_notes, non_empty_cells)
            continue

        append_unique_note(notes, seen_notes, non_empty_cells)

    schema = {
        "slug": slug,
        "title": title,
        "category": category_name,
        "machine_type": sheet_name,
        "source_workbook": path.name,
        "source_sheet": sheet_name,
        "metadata_fields": metadata_fields,
        "sections": sections,
        "closing_fields": closing_fields,
        "notes": notes,
    }

    unfilled = {
        "checklist_type": slug,
        "category": category_name,
        "machine_type": sheet_name,
        "title": title,
        "source_workbook": path.name,
        "metadata": {field["id"]: "" for field in metadata_fields},
        "sections": [
            {
                "title": section["title"],
                "items": [
                    {
                        "id": entry["id"],
                        "serial_no": entry["serial_no"],
                        "item": entry["item"],
                        "question": entry["question"],
                        "specified_value": entry.get("specified_value", ""),
                        "answer_type": entry["answer_type"],
                        "value": {side["id"]: "" for side in entry.get("side_answers", [])}
                        if entry.get("input_type") == "side_select"
                        else "",
                    }
                    for entry in section["items"]
                ],
            }
            for section in sections
        ],
        "summary": {field["id"]: "" for field in closing_fields},
    }

    return schema, unfilled


def parse_checklist(path: Path) -> tuple[dict, dict]:
    candidates = []
    for sheet_name, rows in read_workbook_sheets(path):
        if not rows:
            continue
        title = normalize_text(row_text(rows[0]))
        try:
            normalized_workbook = normalize_text(row_text([cell for row in rows[:10] for cell in row]))
            if "VISUAL INSPECTION" in normalized_workbook and "FIRST" in normalized_workbook and "LAST" in normalized_workbook:
                schema, unfilled = build_first_last_piece_payload(path, sheet_name)
            elif "START UP & END OF SHIFT CHECKLIST" in title:
                schema, unfilled = build_startup_shift_payload(path, sheet_name, rows)
            else:
                schema, unfilled = build_standard_category_payload(path, sheet_name, rows)
        except Exception:
            continue

        score = count_checklist_items(schema) * 10 + len(schema.get("metadata_fields", [])) * 2
        if "OLD" in sheet_name.upper():
            score -= 5
        candidates.append((score, schema, unfilled))

    if not candidates:
        raise ValueError(f"Unable to parse workbook: {path}")

    _, schema, unfilled = max(candidates, key=lambda entry: entry[0])
    return schema, unfilled


def main() -> None:
    SCHEMA_DIR.mkdir(parents=True, exist_ok=True)
    TEMPLATE_DIR.mkdir(parents=True, exist_ok=True)
    WORKBOOK_DIR.mkdir(parents=True, exist_ok=True)

    checklist_service = ChecklistService(SCHEMA_DIR, TEMPLATE_DIR, ROOT / "data" / "manifest.json")
    checklist_service.load_manifest(regenerate_on_error=False)
    expected_schema_paths = set()
    expected_template_paths = set()
    generated_ids = set()

    def is_workbook_file(path: Path) -> bool:
        return path.suffix.lower() == ".xlsx" and not path.name.startswith("~$")

    workbook_paths = {path.resolve(): path for path in WORKBOOK_DIR.rglob("*.xlsx") if is_workbook_file(path)}
    for path in ROOT.glob("*.xlsx"):
        if not is_workbook_file(path):
            continue
        workbook_paths.setdefault(path.resolve(), path)

    for workbook_path in sorted(workbook_paths.values()):
        schema, unfilled = parse_checklist(workbook_path)
        category_slug = slugify(schema["category"])
        schema_subdir = SCHEMA_DIR / category_slug
        template_subdir = TEMPLATE_DIR / category_slug
        schema_subdir.mkdir(parents=True, exist_ok=True)
        template_subdir.mkdir(parents=True, exist_ok=True)

        schema_path = schema_subdir / f"{schema['slug']}.json"
        template_path = template_subdir / f"{schema['slug']}.json"
        schema_path.write_text(json.dumps(schema, indent=2), encoding="utf-8")
        template_path.write_text(json.dumps(unfilled, indent=2), encoding="utf-8")

        checklist_service.register_checklist(
            {
                "id": schema["slug"],
                "slug": schema["slug"],
                "category": schema["category"],
                "title": schema["machine_type"],
                "machine_type": schema["machine_type"],
                "json_path": str(schema_path.relative_to(ROOT)).replace("\\", "/"),
                "unfilled_path": str(template_path.relative_to(ROOT)).replace("\\", "/"),
                "excel_template": str(workbook_path.relative_to(ROOT)).replace("\\", "/")
                    if workbook_path.is_relative_to(ROOT) else str(workbook_path),
                "source_workbook": schema["source_workbook"],
                "template": "dynamic_form.html",
                "flask_template": "form.html",
                "form_path": f"/checklist/{schema['slug']}",
                "active": True,
            },
            save=False,
        )
        generated_ids.add(schema["slug"])
        expected_schema_paths.add(schema_path.resolve())
        expected_template_paths.add(template_path.resolve())

    manifest = checklist_service.load_manifest(regenerate_on_error=False)
    manifest["checklists"] = [
        entry for entry in manifest.get("checklists", [])
        if (entry.get("id") or entry.get("slug")) in generated_ids
    ]
    manifest = checklist_service.save_manifest(manifest)

    for path in SCHEMA_DIR.rglob("*.json"):
        if path.name == "manifest.json":
            continue
        if path.resolve() not in expected_schema_paths:
            path.unlink(missing_ok=True)

    for path in TEMPLATE_DIR.rglob("*.json"):
        if path.resolve() not in expected_template_paths:
            path.unlink(missing_ok=True)

    for root_dir in (SCHEMA_DIR, TEMPLATE_DIR):
        for directory in sorted((path for path in root_dir.rglob("*") if path.is_dir()), reverse=True):
            if not any(directory.iterdir()):
                directory.rmdir()

    print(f"Generated {len(manifest.get('checklists', []))} checklist schemas and unfilled templates.")


if __name__ == "__main__":
    main()
