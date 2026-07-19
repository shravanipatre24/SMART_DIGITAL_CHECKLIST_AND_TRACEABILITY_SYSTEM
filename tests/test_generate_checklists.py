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


<<<<<<< HEAD
def test_parse_dlt_groups_lh_rh_ok_nok_inputs():
=======
def test_parse_dlt_split_ok_nok_inputs():
>>>>>>> 630d398a76bf63b4cad802fe76af1d6428f1fa40
    workbook_path = (
        Path(__file__).resolve().parents[1]
        / "workbooks"
        / "3. EP6 START & End of shift checklist"
        / "2. DLT.xlsx"
    )

    schema, _ = generate_checklists.parse_checklist(workbook_path)
<<<<<<< HEAD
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
=======
    dlt_items = [item for section in schema["sections"] for item in section["items"] if item["serial_no"] == "15"]

    assert len(dlt_items) == 2
    assert any(item["item"] == "LH side OK/NOK" for item in dlt_items)
    assert any(item["item"] == "RH side OK/NOK" for item in dlt_items)
    assert all(item["specified_value"] in {"LH side OK/NOK", "RH side OK/NOK"} for item in dlt_items)
>>>>>>> 630d398a76bf63b4cad802fe76af1d6428f1fa40
