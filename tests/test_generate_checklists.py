import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import generate_checklists


def test_parse_startup_shift_duplicate_serial_row_skip():
    workbook_path = (
        Path(__file__).resolve().parents[1]
        / "workbooks"
        / "3. EP6 START & End of shift checklist"
        / "1. EP6 CRIMPING STARTUP.xlsx"
    )

    schema, _ = generate_checklists.parse_checklist(workbook_path)

    items = [item for section in schema["sections"] for item in section["items"]]
    assert not any(
        "Machine Air Pressure" in item["question"] or "Machine Air Pressure" in item["item"]
        for item in items
    )
    assert any(item["serial_no"] == "5" and "Released a emergency botton" in item["question"] for item in items)


def test_parse_dlt_groups_lh_rh_ok_nok_inputs():
    workbook_path = (
        Path(__file__).resolve().parents[1]
        / "workbooks"
        / "3. EP6 START & End of shift checklist"
        / "2. DLT.xlsx"
    )

    schema, _ = generate_checklists.parse_checklist(workbook_path)
    items = [item for section in schema["sections"] for item in section["items"]]
    startup_item = next(item for item in items if item["id"] == "activity_15")
    end_shift_item = next(item for item in items if item["id"] == "activity_21")

    for item in (startup_item, end_shift_item):
        assert item["input_type"] == "side_select"
        assert item["answer_type"] == "SIDE_OK_NOK"
        assert item["specified_value"] == "RH OK | LH OK"
        assert [side["label"] for side in item["side_answers"]] == ["RH", "LH"]
        assert [side["specified_value"] for side in item["side_answers"]] == ["RH OK", "LH OK"]

    assert next(item for item in items if item["id"] == "activity_17")["serial_no"] == "1"
    assert next(item for item in items if item["id"] == "activity_23")["serial_no"] == "1"
