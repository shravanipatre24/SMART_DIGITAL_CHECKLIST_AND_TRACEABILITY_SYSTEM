import json
import openpyxl
import re
import shutil
from pathlib import Path
from datetime import datetime
from openpyxl.styles import Alignment, Font
<<<<<<< HEAD
from openpyxl.utils.cell import column_index_from_string, get_column_letter
=======
>>>>>>> 630d398a76bf63b4cad802fe76af1d6428f1fa40
from excel_maps import get_cell_address

# --- CORE SETTINGS ---
BASE_DIR = Path(__file__).resolve().parent
TEMPLATE_DIR = BASE_DIR / "data" / "checklists"
SUBMISSION_BASE = BASE_DIR / "data" / "submissions"
ACTIVE_DIR = BASE_DIR / "data" / "active"

# Workbook Registry - Must match your folder names and file names
WORKBOOK_MAP = {
    "fms": "FMS.xlsx",
    "fan_motor_assembly_balancing": "FanMotorAB.xlsx",
    "leak_testing": "LeakTesting.xlsx",
    "wheel_crimping": "Wheel crimping.xlsx",
    "module_assembly_testing": "ModuleAssembly.xlsx",
    "1_ep6_crimping_startup": "1. EP6 CRIMPING STARTUP.xlsx",
    "1b_clinching": "1b CLINCHING.xlsx",
    "2_dlt": "2. DLT.xlsx",
    "3_module_assly": "3. MODULE ASSLY.xlsx",
    "4_ep6_final_testing_startup": "4. EP6 FINAL TESTING STARTUP.xlsx",
    "5_fan_motor_assembly": "5. FAN MOTOR ASSEMBLY.xlsx",
    "6_balancing": "6. BALANCING.xlsx",
    "7_fms": "7. FMS.xlsx",
<<<<<<< HEAD
    "8_ep6_firewall_startup": "8. EP6 FIREWALL STARTUP.xlsx"

=======
    "8_ep6_firewall_startup": "8. EP6 FIREWALL STARTUP.xlsx",
    "fan_motor_and_balancing1": "FAN MOTOR AND BALANCING.xlsx",
    "fms_assembly": "FMS ASSEMBLY.xlsx",
>>>>>>> 630d398a76bf63b4cad802fe76af1d6428f1fa40
}


def _load_manifest_entry(checklist_slug):
    for manifest_path in (BASE_DIR / "data" / "manifest.json", TEMPLATE_DIR / "manifest.json"):
        if not manifest_path.exists():
            continue
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            continue

        entries = manifest.get("checklists", manifest) if isinstance(manifest, dict) else manifest
        if not isinstance(entries, list):
            continue

        for entry in entries:
            if not isinstance(entry, dict):
                continue
            if checklist_slug in {entry.get("id"), entry.get("slug")}:
                return entry
    return None


def _resolve_workbook_template(checklist_slug):
    entry = _load_manifest_entry(checklist_slug)
    if entry:
        excel_template = entry.get("excel_template") or entry.get("source_workbook")
        if excel_template:
            path = Path(excel_template)
            candidates = []
            if path.is_absolute():
                candidates.append(path)
            else:
                candidates.extend([BASE_DIR / path, TEMPLATE_DIR / path.name])
            for candidate in candidates:
                if candidate.exists():
                    return candidate

    template_name = WORKBOOK_MAP.get(checklist_slug)
    return TEMPLATE_DIR / template_name if template_name else None

def process_submission_to_excel(relative_json_path):
    """
    Processes the operator's JSON submission into the Master Excel.
    """
    path_parts = str(relative_json_path).replace('\\', '/').split('/')
    if len(path_parts) < 2:
        return None

    checklist_slug = path_parts[1]
    json_filename = path_parts[-1]
    json_path = SUBMISSION_BASE / relative_json_path

    # Extract Batch ID and Sequence Number (e.g., B001 and 1)
    batch_match = re.search(r'([A-Z0-9]+)', json_filename)
    seq_match = re.search(r'\((\d+)\)', json_filename)
    
    batch_id = batch_match.group(1) if batch_match else "B001"
    seq_num = seq_match.group(1) if seq_match else "1"

<<<<<<< HEAD
    template_name = WORKBOOK_MAP.get(checklist_slug)
    if not template_name:
        print(f"Error: No workbook mapped for slug '{checklist_slug}'")
        return None

=======
    template_file = _resolve_workbook_template(checklist_slug)
    if not template_file:
        print(f"Error: No workbook mapped for slug '{checklist_slug}'")
        return None

    template_name = template_file.name
>>>>>>> 630d398a76bf63b4cad802fe76af1d6428f1fa40
    active_file = ACTIVE_DIR / f"{batch_id}_{template_name}"
    
    # Create active file from template if it doesn't exist
    if not active_file.exists():
<<<<<<< HEAD
        template_file = TEMPLATE_DIR / template_name
=======
>>>>>>> 630d398a76bf63b4cad802fe76af1d6428f1fa40
        if template_file.exists():
            shutil.copy(template_file, active_file)
            print(f"Created new active file: {active_file.name}")

    try:
        with open(json_path, 'r') as f:
            data = json.load(f)

        wb = openpyxl.load_workbook(active_file)
        
        # --- TAB SELECTION LOGIC ---
        machine_name = data.get("machine_type")
        if machine_name in wb.sheetnames:
            ws = wb[machine_name]
        else:
            # Fallback: try case-insensitive partial match for tabs
            found = False
            for sheet in wb.sheetnames:
                if machine_name and machine_name.lower() in sheet.lower():
                    ws = wb[sheet]
                    found = True
                    break
            if not found:
                ws = wb.active

        def write_to_excel(data_dict):
            for field_id, value in data_dict.items():
                cell_address = get_cell_address(checklist_slug, str(seq_num), field_id)
                
                if cell_address:
                    try:
                        display_val = str(value)
                        target_cell_address = cell_address
<<<<<<< HEAD
=======

                        # --- SPECIAL 4-COLUMN TICK LOGIC FOR DLT POKA YOKE ---
                        if checklist_slug == "2_dlt" and field_id in ["activity_15", "activity_20"]:
                            col_letter = cell_address[0]
                            row_num = cell_address[1:]
                            val_up = display_val.upper()
                            
                            if "LH" in val_up:
                                offset = 0 if "OK" in val_up and "NOT" not in val_up else 1
                            elif "RH" in val_up:
                                offset = 2 if "OK" in val_up and "NOT" not in val_up else 3
                            else:
                                offset = 0
                            
                            target_col = chr(ord(col_letter) + offset)
                            target_cell_address = f"{target_col}{row_num}"
                            display_val = "✓"

>>>>>>> 630d398a76bf63b4cad802fe76af1d6428f1fa40
                        cell = ws[target_cell_address]
                        target_cell = cell
                        
                        # Handle Merged Cells
                        if isinstance(cell, openpyxl.cell.cell.MergedCell):
                            for merged_range in ws.merged_cells.ranges:
                                if target_cell_address in merged_range:
                                    target_cell = ws.cell(merged_range.min_row, merged_range.min_col)
                                    break
                        
<<<<<<< HEAD
                        target_cell.value = display_val
                        target_cell.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)

                        # --- DYNAMIC STYLING ---
                        if checklist_slug in ["1b_clinching", "2_dlt"]:
                            if field_id in ["shift", "condition", "date"]:
                                target_cell.font = Font(name='Times New Roman', size=14, bold=True)
                            elif field_id.startswith("summary_") or field_id in ["set_up_approved_by_cc","set_up_approved_time","set_up_done_by","set_up_done_by_oe"]:
                                target_cell.font = Font(name='Times New Roman', size=12)
                            else:
                                target_cell.font = Font(name='Times New Roman', size=12)
                        elif checklist_slug in ["3_module_assly","4_ep6_final_testing_startup","1_ep6_crimping_startup","5_fan_motor_assembly","6_balancing","7_fms","8_ep6_firewall_startup"]:
                            if field_id in ["shift", "condition", "date"]:
                                target_cell.font = Font(name='Times New Roman', size=55, bold=True)
                            elif field_id.startswith("summary_") or field_id in ["set_up_approved_by_cc","set_up_approved_time","set_up_done_by","set_up_done_by_oe"]:
                                target_cell.font = Font(name='Times New Roman', size=55)
                            else:
                                target_cell.font = Font(name='Times New Roman', size=55, bold=True)
                        elif checklist_slug in ["wheel_crimping"]:
                            if field_id in ["shift", "condition", "date"]:
                                target_cell.font = Font(name='Times New Roman', size=7, bold=True)
                            elif field_id.startswith("summary_") or field_id in ["set_up_approved_by_cc","set_up_approved_time","set_up_done_by","set_up_done_by_oe"]:
                                target_cell.font = Font(name='Times New Roman', size=5)
                            else:
                                target_cell.font = Font(name='Times New Roman', size=5, bold=True)
                        else:
                            target_cell.font = Font(name='Times New Roman', size=11)

                    except Exception as e:
                        print(f"Mapping Error for {field_id}: {e}")
    # Inside process_submission_to_excel right before processing metadata:
        if "metadata" in data:
            # Normalize common metadata key variations if necessary
            normalized_meta = {}
            for k, v in data["metadata"].items():
                clean_key = k.replace("metadata_", "").lower()
                normalized_meta[clean_key] = v
            write_to_excel(normalized_meta)
=======
                        # Write value — let the Excel template's own cell formatting handle font/size
                        target_cell.value = display_val
                        target_cell.alignment = Alignment(horizontal='center', vertical='center')

                    except Exception as e:
                        print(f"Mapping Error for {field_id}: {e}")
>>>>>>> 630d398a76bf63b4cad802fe76af1d6428f1fa40

        # Process all data parts
        if "metadata" in data:
            write_to_excel(data["metadata"])

        if "sections" in data:
            for section in data["sections"]:
                items_dict = {item["id"]: item.get("value", "") for item in section.get("items", [])}
                write_to_excel(items_dict)

        if "summary" in data:
            write_to_excel(data["summary"])

        wb.save(active_file)
        print(f"--- Successfully saved to {active_file.name} ---")
        
    except Exception as e:
        print(f"Processing Error: {e}")
<<<<<<< HEAD
        raise RuntimeError(f"Failed to update active Excel file '{active_file}': {e}") from e
=======
>>>>>>> 630d398a76bf63b4cad802fe76af1d6428f1fa40
    
    return str(active_file)

def add_supervisor_approval(batch_id, sequence, approver_name, checklist_slug, template_name, approval_time=None):
    """
    Stamps the supervisor's name and approval time into the correct Excel cells.

    Two families of checklists use different field IDs:
      - Setup checklists (fms, fan_motor_assembly_balancing, leak_testing,
        wheel_crimping, module_assembly_testing):
          set_up_approved_by_cc  → supervisor name
          set_up_approved_time   → approval timestamp

      - Shift checklists (1_ep6_crimping_startup, 1b_clinching, 2_dlt,
        3_module_assly, 4_ep6_final_testing_startup, 5_fan_motor_assembly,
        6_balancing, 7_fms, 8_ep6_firewall_startup):
          summary_shift_start_up_check_list_name_sign_of_approving_cell_coordinator
          summary_end_of_shift_check_points_name_sign_of_approving_cell_coordinator
    """
    active_file = ACTIVE_DIR / f"{batch_id}_{template_name}"
    if not active_file.exists():
        return False

    if approval_time is None:
        approval_time = datetime.now().strftime("%Y-%m-%d %H:%M")

    # Determine which field IDs carry the approval data for this slug
    SETUP_SLUGS = {
        "fms", "fan_motor_assembly_balancing", "leak_testing",
        "wheel_crimping", "module_assembly_testing",
    }
<<<<<<< HEAD
=======
    FPA_SLUGS = {
        "fan_motor_and_balancing", "fan_motor_and_balancing1",
        "fms_assembly",
    }
>>>>>>> 630d398a76bf63b4cad802fe76af1d6428f1fa40
    if checklist_slug in SETUP_SLUGS:
        approvals = {
            "set_up_approved_by_cc": approver_name,
            "set_up_approved_time":  approval_time,
        }
<<<<<<< HEAD
=======
    elif checklist_slug in FPA_SLUGS:
        approvals = {
            "summary_approved_by_cc": approver_name,
        }
>>>>>>> 630d398a76bf63b4cad802fe76af1d6428f1fa40
    else:
        # Shift-start / end-of-shift checklists — write to both startup and
        # end-of-shift coordinator cells so whichever section is present gets stamped
        approvals = {
            "summary_shift_start_up_check_list_name_sign_of_approving_cell_coordinator": approver_name,
            "summary_end_of_shift_check_points_name_sign_of_approving_cell_coordinator": approver_name,
        }

    try:
        wb = openpyxl.load_workbook(active_file)
        ws = wb.active

        def _write_cell(field_id, value):
            cell_address = get_cell_address(checklist_slug, str(sequence), field_id)
            if not cell_address:
                return
            cell = ws[cell_address]
            target_cell = cell
            if isinstance(cell, openpyxl.cell.cell.MergedCell):
                for merged_range in ws.merged_cells.ranges:
                    if cell_address in merged_range:
                        target_cell = ws.cell(merged_range.min_row, merged_range.min_col)
                        break
            target_cell.value = str(value)
            target_cell.font = Font(name='Calibri', size=12, bold=True)
<<<<<<< HEAD
            target_cell.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
=======
            target_cell.alignment = Alignment(horizontal='center', vertical='center')
>>>>>>> 630d398a76bf63b4cad802fe76af1d6428f1fa40

        for field_id, value in approvals.items():
            _write_cell(field_id, value)

        wb.save(active_file)
        return True
    except Exception as e:
        print(f"Approval Error: {e}")
        return False
