# excel_maps.py

# ---------------------------------------------------------
# 1. HARDCODED COLUMN MAPS (Unique for every checklist)
# ---------------------------------------------------------

# FMS starts at Column E
FS_COL_MAP = {
    "1": "F", "2": "G", "3": "H", "4": "I", "5": "J", "6": "K"
}

# Fan Motor Assembly starts at Column F
FAN_MOTOR_COL_MAP = {
    "1": "F", "2": "G", "3": "H", "4": "I", "5": "J", "6": "K"
}

# Leak Testing starts at Column F
LEAK_TESTING_COL_MAP = {
    "1": "E", "2": "F", "3": "G", "4": "H", "5": "I", "6": "J"
}
WHEEL_CRIMPING_COL_MAP = {
<<<<<<< HEAD
    "1": "E", "2": "F", "3": "G", "4": "H", "5": "I"
    
=======
    "1": "E", "2": "F", "3": "G", "4": "H", "5": "I",
    "6": "J", "7": "K", "8": "L", "9": "M"
>>>>>>> 630d398a76bf63b4cad802fe76af1d6428f1fa40
}

# Module Assembly starts at Column F (Update if this one is different!)
MODULE_ASSY_COL_MAP = {
    "1": "F", "2": "G", "3": "H", "4": "I", "5": "J", "6": "K"
}
EP6_CRIMPING_COL_MAP = {
    "1": "F",  # 1st Submission -> Column F
    "2": "G",  # 2nd Submission -> Column G
    "3": "H",  # 3rd Submission -> Column H
    "4": "I",  # 4th Submission -> Column I
    "5": "J",  # 5th Submission -> Column J
    "6": "K",  # 6th Submission -> Column K
    "7": "L",  # 7th Submission -> Column L
    "8": "M",  # 8th Submission -> Column M
    "9": "N"   # 9th Submission -> Column N
}
DLT_COL_MAP = {
<<<<<<< HEAD
    "1": "E", "2": "F", "3": "G", "4": "H", "5": "I", "6": "J"
=======
    "1": "E", "2": "I", "3": "M", "4": "Q", "5": "U", "6": "Y"
>>>>>>> 630d398a76bf63b4cad802fe76af1d6428f1fa40
}
CLINCHING_COL_MAP = {
    "1": "E", "2": "F", "3": "G", "4": "H", "5": "I", 
    "6": "J", "7": "K", "8": "L", "9": "M", "10": "N",
    "11": "O", "12": "P", "13": "Q", "14": "R", "15": "S"
}
MODULE_ASSY_ALTROZ_COL_MAP = {
    "1": "E", "2": "F", "3": "G", "4": "H", "5": "I", 
    "6": "J", "7": "K", "8": "L", "9": "M"
}
FINAL_TESTING_COL_MAP = {
    "1": "E", "2": "F", "3": "G", "4": "H", "5": "I", 
    "6": "J", "7": "K", "8": "L", "9": "M"
}
FAN_MOTOR_ASSY_COL_MAP = {
    "1": "E", "2": "F", "3": "G", "4": "H", "5": "I", 
    "6": "J", "7": "K", "8": "L", "9": "M"
}
BALANCING_COL_MAP = {
    "1": "E", "2": "F", "3": "G", "4": "H", "5": "I", 
    "6": "J", "7": "K", "8": "L", "9": "M"
}
FMS_COL_MAP = {
    "1": "F", "2": "G", "3": "H", "4": "I", "5": "J", 
    "6": "K", "7": "L", "8": "M", "9": "N"
}
<<<<<<< HEAD
=======

FAN_MOTOR_EP6_90_COL_MAP = {
    "1": "K",
    "2": "L",
    "3": "M",
    "4": "N"
}
FMS_ASSEMBLY_90_COL_MAP = {
    "1": "J",
    "2": "K",
    "3": "L",
    "4": "M",
    "5": "N",
    "6": "O",
    "7": "P"
}
>>>>>>> 630d398a76bf63b4cad802fe76af1d6428f1fa40

# ---------------------------------------------------------
# 2. INDIVIDUAL CHECKLIST ROW MAPS
# ---------------------------------------------------------

FS_ROW_MAP = {
    # Metadata (Vertical Layout)
    "date": 2,
    "condition": 3,
    "model_change_from": 4,
    "model_to": 5,
    "shift": 6,

    # OFFLINE ACTIVITY (Items 1-3)
    "activity_01": 8,
    "activity_02": 9,
    "activity_03": 10,

    # ON LINE ACTIVITY (Items 4-10)
    "activity_04": 12,
    "activity_05": 13,
    "activity_06": 14,
    "activity_07": 15,
    "activity_08": 16,
    "activity_09": 17,
    "activity_10": 18,

    # OFFLINE ACTIVITY - POST (Items 11-13)
    "activity_11": 20,
    "activity_12": 21,
    "activity_13": 22,

    # Closing Fields / Signatures
    "set_up_start_time": 23,
    "set_up_end_time": 24,
    "total_set_up_time": 25,
    "set_up_done_by": 26,
    "set_up_approved_by_cc": 27,
    "set_up_approved_time": 28
}

FAN_MOTOR_MAP = {
    "date": 2, "condition": 3, "model_change_from": 4, "model_to": 5, "shift": 6,
    "activity_01": 8, "activity_02": 9, "activity_03": 10, "activity_04": 11,
    "activity_05": 13, "activity_06": 14, "activity_07": 15, "activity_08": 16, 
    "activity_09": 17, "activity_10": 18, "activity_11": 19, "activity_12": 20,
    "activity_13": 22, "activity_14": 23, "activity_15": 24,
    "set_up_start_time": 25, "set_up_end_time": 26, "total_set_up_time": 27,
    "set_up_done_by": 28, "set_up_approved_by_cc": 29, "set_up_approved_time": 30
}

LEAK_TESTING_MAP = {
    "date": 2, "condition": 3, "model_change_from": 4, "model_to": 5, "shift": 6,
    "activity_01": 8, "activity_02": 9, "activity_03": 10,
    "activity_04": 12, "activity_05": 13, "activity_06": 14, "activity_07": 15,
    "activity_08": 16, "activity_09": 17, "activity_10": 18, "activity_11": 19, "activity_12": 20,
    "activity_13": 22, "activity_14": 23, "activity_15": 24,
    "set_up_start_time": 25, "set_up_end_time": 26, "total_set_up_time": 27,
    "set_up_done_by": 28, "set_up_approved_by_cc": 29, "set_up_approved_time": 30
}
WHEEL_CRIMPING_ROW_MAP = {
    # Metadata Fields
    "date": 2,
    "condition": 3,
    "model_change_from": 4,
    "model_to": 5,
    "shift": 6,

    # Offline Activities (1-5)
    "activity_01": 8, "activity_02": 9, "activity_03": 10, "activity_04": 11, "activity_05": 12,

    # Online Activities (6-22)
    "activity_06": 14, "activity_07": 15, "activity_08": 16, "activity_09": 17, "activity_10": 18,
    "activity_11": 19, "activity_12": 20, "activity_13": 21, "activity_14": 22, "activity_15": 23,
    "activity_16": 24, "activity_17": 25, "activity_18": 26, "activity_19": 27, "activity_20": 28,
    "activity_21": 29, "activity_22": 30,

    # Post-Offline Activities (23-26)
    "activity_23": 32, "activity_24": 33, "activity_25": 34, "activity_26": 35,

    # Closing / Timing Fields
    "set_up_start_time": 36,
    "set_up_end_time": 37,
    "total_set_up_time": 38,
    "set_up_done_by_oe": 39,
    "set_up_approved_by_cc": 40,
    "set_up_verified_by_setter": 41,
    "set_up_approved_time": 42
}

MODULE_ASSY_MAP = {
    "date": 2, "condition": 3, "model_change_from": 4, "model_to": 5, "shift": 6,
    "activity_01": 8, "activity_02": 9, "activity_03": 10, "activity_04": 11,
    "activity_05": 13, "activity_06": 14, "activity_07": 15, "activity_08": 16, 
    "activity_09": 17, "activity_10": 18, "activity_11": 19, "activity_12": 20,
    "activity_13": 22, "activity_14": 23, "activity_15": 24,
    "set_up_start_time": 25, "set_up_end_time": 26, "total_set_up_time": 27,
    "set_up_done_by": 28, "set_up_approved_by_cc": 29, "set_up_approved_time": 30
}
EP6_CRIMPING_MAP = {
    # Metadata (Top section)
<<<<<<< HEAD
    # Metadata
=======
>>>>>>> 630d398a76bf63b4cad802fe76af1d6428f1fa40
    "shift": 3,      
    "condition": 4,  
    "date": 5,       

<<<<<<< HEAD
    # SHIFT START UP (Rows 7 to 18)
=======
>>>>>>> 630d398a76bf63b4cad802fe76af1d6428f1fa40
    "activity_01": 7,
    "activity_02": 8,
    "activity_03": 9,
    "activity_04": 10,
<<<<<<< HEAD
    "activity_05": 12,
    "activity_06": 13,
    "activity_07": 14,
    "activity_08": 15,
    "activity_09": 16,
    "activity_10": 17,

    # POKA YOKE Start Up (Rows 21 to 23)
    "activity_11": 19,
    "activity_12": 20,
    "activity_13": 21,
    "activity_14": 22,


    "activity_15": 26,
    "activity_16": 27,

    # End of Shift Poka Yoke (Rows 30 to 32)
    "activity_17": 28,
    "activity_18": 30,
    "activity_19": 31,
    "activity_20": 32,
    "activity_21": 33,

    # Summary Signatures
    "summary_shift_start_up_check_list_name_sign_of_person_attending": 23,
    "summary_shift_start_up_check_list_name_sign_of_approving_cell_coordinator": 24,
    "summary_end_of_shift_check_points_name_sign_of_person_attending": 34,
    "summary_end_of_shift_check_points_name_sign_of_approving_cell_coordinator": 35
=======
    "activity_06": 12,
    "activity_07": 13,
    "activity_08": 14,
    "activity_09": 15,
    "activity_10": 16,
    "activity_11": 17,

    # Poka Yoke Start Up (Adjusted to rows 21-24)
    "activity_12": 19,
    "activity_13": 20,
    "activity_14": 21,
    "activity_15": 22,

    # END OF SHIFT (Adjusted to rows 27-29)
    "activity_16": 26,
    "activity_17": 27,
    "activity_18": 28,

    # End of Shift Poka Yoke (Adjusted to rows 31-34)
    "activity_19": 30,
    "activity_20": 31,
    "activity_21": 32,
    "activity_22": 33,

    # Summary Signatures (Adjusted for exact alignment)
    "summary_shift_start_up_check_list_name_sign_of_person_attending": 34,
    "summary_shift_start_up_check_list_name_sign_of_approving_cell_coordinator": 35,
    "summary_end_of_shift_check_points_name_sign_of_person_attending": 23,
    "summary_end_of_shift_check_points_name_sign_of_approving_cell_coordinator": 24
>>>>>>> 630d398a76bf63b4cad802fe76af1d6428f1fa40
}
DLT_ROW_MAP = {
    # Metadata
    "shift": 3,      
    "condition": 4,  
    "date": 5,       

    # SHIFT START UP (Rows 7 to 18)
    "activity_01": 7,
    "activity_02": 8,
    "activity_03": 9,
    "activity_04": 10,
    "activity_05": 11,
    "activity_06": 12,
    "activity_07": 13,
    "activity_08": 14,
    "activity_09": 15,
    "activity_10": 16,
    "activity_11": 17,
    "activity_12": 18,

    # POKA YOKE Start Up (Rows 21 to 23)
    "activity_13": 19,
    "activity_14": 20,
<<<<<<< HEAD

    "activity_15": 22,

    # END OF SHIFT (Rows 26 to 28)
    
    "activity_17": 24,
    "activity_18": 28,

    # End of Shift Poka Yoke (Rows 30 to 32)
    "activity_19": 29,
    "activity_20": 30,
    
    "activity_21": 32,
    "activity_23": 34,
=======
    "activity_15": 21,

    # END OF SHIFT (Rows 26 to 28)
    "activity_16": 24,
    "activity_17": 28,
    "activity_18": 29,

    # End of Shift Poka Yoke (Rows 30 to 32)
    "activity_19": 30,
    "activity_20": 31,
    "activity_21": 34,
>>>>>>> 630d398a76bf63b4cad802fe76af1d6428f1fa40

    # Summary Signatures
    "summary_shift_start_up_check_list_name_sign_of_person_attending": 25,
    "summary_shift_start_up_check_list_name_sign_of_approving_cell_coordinator": 26,
    "summary_end_of_shift_check_points_name_sign_of_person_attending": 35,
    "summary_end_of_shift_check_points_name_sign_of_approving_cell_coordinator": 36
}
CLINCHING_ROW_MAP = {
    # Metadata Fields
    "shift": 4,
    "condition": 5,
    "date": 6,

    # SHIFT START UP CHECK LIST (Items 1-14)
    "activity_01": 8,
    "activity_02": 9,
    "activity_03": 10,
    "activity_04": 11,
    "activity_05": 12,
    "activity_06": 13,
    "activity_07": 14,
    "activity_08": 15,
    "activity_09": 16,
    "activity_10": 17,
    "activity_11": 18,
    "activity_12": 19,
    "activity_13": 20,
    "activity_14": 21,

    # POKA YOKE VALIDATION (Startup)
    "activity_15": 23,
    "activity_16": 24,
    "activity_17": 25,

    # END OF SHIFT CHECK POINTS
    "activity_18": 29,
    "activity_19": 30,
    "activity_20": 31,

    # POKA YOKE VALIDATION (End of Shift)
    "activity_21": 33,
    "activity_22": 34,
    "activity_23": 35,

    # Signatures / Summary
    "summary_shift_start_up_check_list_name_sign_of_person_attending": 26,
    "summary_shift_start_up_check_list_name_sign_of_approving_cell_coordinator": 27,
    "summary_end_of_shift_check_points_name_sign_of_person_attending": 36,
    "summary_end_of_shift_check_points_name_sign_of_approving_cell_coordinator": 37
}
MODULE_ASSY_ALTROZ_ROW_MAP = {
    # Metadata
    "shift": 3,
    "condition": 4,
    "date": 5,

    # SHIFT START UP CHECK LIST (Items 1-9)
    "activity_01": 7,
    "activity_02": 8,
    "activity_03": 9,
    "activity_04": 10,
    "activity_05": 11,
    "activity_06": 12,
    "activity_07": 13,
    "activity_08": 14,
    "activity_09": 15,

    # POKA YOKE START UP
    "activity_10": 17,
    "activity_11": 19,
    "activity_12": 20,

    # Signatures Start Up
    "summary_shift_start_up_check_list_name_sign_of_person_attending": 21,
    "summary_shift_start_up_check_list_name_sign_of_approving_cell_coordinator": 22,

    # END OF SHIFT CHECK POINTS
    "activity_13": 24,
    "activity_14": 25,
    "activity_15": 26,

    # POKA YOKE END OF SHIFT
    "activity_16": 29,
    "activity_17": 31,
    "activity_18": 32,

    # Signatures End of Shift
    "summary_end_of_shift_check_points_name_sign_of_person_attending": 33,
    "summary_end_of_shift_check_points_name_sign_of_approving_cell_coordinator": 34
}
FINAL_TESTING_ROW_MAP = {
    # Metadata
    "shift": 2,
    "condition": 3,
    "date": 4,

    # SHIFT START UP CHECK LIST (Items 1-9)
    "activity_01": 6,
    "activity_02": 7,
    "activity_03": 8,
    "activity_04": 9,
    "activity_05": 10,
    "activity_06": 11,
    "activity_07": 12,
    "activity_08": 13,
    "activity_09": 14,

    # POKA YOKE START UP (Items 9, 10, 11)
    "activity_10": 16,
    "activity_11": 17,
    "activity_12": 18,

    # Startup Signatures
    "summary_shift_start_up_check_list_name_sign_of_person_attending": 19,
    "summary_shift_start_up_check_list_name_sign_of_approving_cell_coordinator": 20,

    # END OF SHIFT CHECK POINTS (Items 1-3)
    "activity_13": 22,
    "activity_14": 23,
    "activity_15": 25,

    # POKA YOKE END OF SHIFT (Items 9, 10, 11)
    "activity_16": 26,
    "activity_17": 27,

    # End of Shift Signatures
    "summary_end_of_shift_check_points_name_sign_of_person_attending": 28,
    "summary_end_of_shift_check_points_name_sign_of_approving_cell_coordinator": 29
}
FAN_MOTOR_ASSY_ROW_MAP = {
    # Metadata
    "shift": 3,
    "condition": 4,
    "date": 5,

    # SHIFT START UP CHECK LIST (Items 1-10)
    "activity_01": 7,
    "activity_02": 8,
    "activity_03": 9,
    "activity_04": 10,
    "activity_05": 11,
    "activity_06": 12,
    "activity_07": 13,
    "activity_08": 14,
    "activity_09": 15,
    "activity_10": 16,

    # POKA YOKE START UP (Items 1-2)
    "activity_11": 18,
    "activity_12": 22,

    # Startup Signatures
    "summary_shift_start_up_check_list_name_sign_of_person_attending": 19,
    "summary_shift_start_up_check_list_name_sign_of_approving_cell_coordinator": 20,

    # END OF SHIFT CHECK POINTS (Items 1-3)
    "activity_13": 23,
    "activity_14": 25,
    
    # End of Shift Signatures
    "summary_end_of_shift_check_points_name_sign_of_person_attending": 26,
    "summary_end_of_shift_check_points_name_sign_of_approving_cell_coordinator": 27
}
BALANCING_ROW_MAP = {
    # Metadata
    "shift": 3,
    "condition": 4,
    "date": 5,

    # SHIFT START UP CHECK LIST (Items 1-11)
    "activity_01": 7,
    "activity_02": 8,
    "activity_03": 9,
    "activity_04": 10,
    "activity_05": 11,
    "activity_06": 12,
    "activity_07": 13,
    "activity_08": 14,
    "activity_09": 15,
    "activity_10": 16,
    "activity_11": 17,

    # POKA YOKE START UP (Items 1-2)
    "activity_12": 19,
    "activity_13": 20,

    # Startup Signatures
    "summary_shift_start_up_check_list_name_sign_of_person_attending": 21,
    "summary_shift_start_up_check_list_name_sign_of_approving_cell_coordinator": 22,

    # END OF SHIFT CHECK POINTS (Items 1-3)
    "activity_14": 24,
    "activity_15": 25,
    "activity_16": 26,

    # POKA YOKE END OF SHIFT (Items 1-2)
    "activity_17": 28,
    "activity_18": 29,

    # End of Shift Signatures
    "summary_end_of_shift_check_points_name_sign_of_person_attending": 30,
    "summary_end_of_shift_check_points_name_sign_of_approving_cell_coordinator": 31
}

FMS_ROW_MAP = {
    # Metadata
    "shift": 3,
    "condition": 4,
    "date": 5,

    # SHIFT START UP CHECK LIST (Items 1-9)
    "activity_01": 7,
    "activity_02": 8,
    "activity_03": 9,
    "activity_04": 10,
    "activity_05": 11,
    "activity_06": 12,
    "activity_07": 13,
    "activity_08": 14,
    "activity_09": 15,

    # POKA YOKE START UP (Items 1-5)
    "activity_10": 17,
    "activity_11": 18,
    "activity_12": 19,
    "activity_13": 20,
    "activity_14": 21,

    # Startup Signatures
    "summary_shift_start_up_check_list_name_sign_of_person_attending": 22,
    "summary_shift_start_up_check_list_name_sign_of_approving_cell_coordinator": 23,

    # END OF SHIFT CHECK POINTS (Items 1-3)
    "activity_15": 25,
    "activity_16": 26,
    "activity_17": 27,

    # POKA YOKE END OF SHIFT (Items 1-5)
    "activity_18": 29,
    "activity_19": 30,
    "activity_20": 31,
    "activity_21": 32,
    "activity_22": 33,

    # End of Shift Signatures
    "summary_end_of_shift_check_points_name_sign_of_person_attending": 34,
    "summary_end_of_shift_check_points_name_sign_of_approving_cell_coordinator": 35
}
FIREWALL_COL_MAP = {
    "1": "E", "2": "F", "3": "G", "4": "H", "5": "I", 
    "6": "J", "7": "K", "8": "L", "9": "M"
}

FIREWALL_ROW_MAP = {
    # Metadata
    "shift": 3,
    "condition": 4,
    "date": 5,

    # SHIFT START UP CHECK LIST (Items 1-8)
    "activity_01": 7,
    "activity_02": 8,
    "activity_03": 9,
    "activity_04": 10,
    "activity_05": 11,
    "activity_06": 12,
    "activity_07": 13,
    "activity_08": 14,

    # Startup Signatures
    "summary_shift_start_up_check_list_name_sign_of_person_attending": 15,
    "summary_shift_start_up_check_list_name_sign_of_approving_cell_coordinator": 16,

    # END OF SHIFT CHECK POINTS (Items 1-2)
    "activity_09": 18,
    "activity_10": 19,

    # End of Shift Signatures
    "summary_end_of_shift_check_points_name_sign_of_person_attending": 20,
    "summary_end_of_shift_check_points_name_sign_of_approving_cell_coordinator": 21
}

<<<<<<< HEAD
=======
FAN_MOTOR_EP6_90_ROW_MAP = {
    # Metadata fields
    "model": 1,        
    "date": 2,         
    "condition": 3,    
    "shift": 4,        

    # Section Items
    "activity_no_of_motor_all_model": 5,
    "activity_no_of_fan_assly_all_model": 6,
    "activity_no_of_nut_all_model": 7,
    "activity_nut_torque_applied_for_fan_motor_assly": 8,
    "activity_balancing_program_number_name": 9,
    "activity_use_of_wrong_balancing_weight": 10,
    "activity_balancing_weight": 11,     
    "activity_balancing_weight_2": 12,   
    "activity_test_rpm_w153": 13,
    "activity_test_rpm_s201_s215_gsl_dsl": 14,
    "activity_test_rpm_nexon_gsl_curvv": 15,
    "activity_max_residual_unbalance_s201_s215_gsl_dsl_w153": 16,
    "activity_max_residual_unbalance_nexon_gsl_curvv": 17,

    # Sign-offs / Bottom Rows
    "activity_max_residual_unbalance": 18,    
    "summary_checked_by_oe": 20,              
    "summary_approved_by_cc": 21,             
    "activity_max_residual_unbalance_2": 23   
}
FMS_ASSEMBLY_90_ROW_MAP = {
    # Metadata Row Addresses
    "model": 1,        # Row 1 Column H (Merged cell)
    "date": 2,         # Row 2 Column H (Merged cell)
    "condition": 3,    # Row 3 Column H (Merged cell)
    "shift": 4,        # Maps to headers dynamically via submission column

    # Inspection Items (Rows 5 to 14 matching Characteristics Sr. No 1 to 9)
    "activity_fan_motor_assly": 5,
    "activity_no_of_shroud": 6,
    "activity_motor_scanning": 7,
    "activity_fan_should_not_touch_to_shroud": 8,
    "activity_screw_for_fms_assly": 9,
    "activity_torque_for_fms_assly_screw": 10,
    "activity_no_of_resistor": 11,
    "activity_screw_for_resistor": 12,
    "activity_torque_for_resistor_assly": 13,
    "activity_presence_of_barcode": 14,

    # Sign-offs / Bottom Metrics Tracking
    "activity_as_per_models_2": 16,           # Final Status Row
    "summary_checked_by_oe": 17,              # Checked By OE Row
    "summary_approved_by_cc": 18,             # Approved By CC Row
    "activity_as_per_models_3": 20              # Time Timestamp Row
}
>>>>>>> 630d398a76bf63b4cad802fe76af1d6428f1fa40



# ---------------------------------------------------------
# 3. MASTER REGISTRY
# ---------------------------------------------------------


CHECKLIST_REGISTRY = {
    "fms": {
        "rows": FS_ROW_MAP,
        "cols": FS_COL_MAP
    },
    "fan_motor_assembly_balancing": {
        "rows": FAN_MOTOR_MAP,
        "cols": FAN_MOTOR_COL_MAP
    },
    "leak_testing": {
        "rows": LEAK_TESTING_MAP,
        "cols": LEAK_TESTING_COL_MAP
    },
    "wheel_crimping": {
        "rows": WHEEL_CRIMPING_ROW_MAP,
        "cols": WHEEL_CRIMPING_COL_MAP
    },
    "module_assembly_testing": {
        "rows": MODULE_ASSY_MAP,
        "cols": MODULE_ASSY_COL_MAP
    },
    "1_ep6_crimping_startup": {
        "rows": EP6_CRIMPING_MAP,
        "cols": EP6_CRIMPING_COL_MAP
    },
    "1b_clinching": {
        "rows": CLINCHING_ROW_MAP,
        "cols": CLINCHING_COL_MAP
    },
<<<<<<< HEAD
    "2_dlt": {
        "rows": DLT_ROW_MAP,
        "cols": DLT_COL_MAP
    },
=======
>>>>>>> 630d398a76bf63b4cad802fe76af1d6428f1fa40
    "3_module_assly": {
        "rows": MODULE_ASSY_ALTROZ_ROW_MAP,
        "cols": MODULE_ASSY_ALTROZ_COL_MAP
    },
    "4_ep6_final_testing_startup": {
        "rows": FINAL_TESTING_ROW_MAP,
        "cols": FINAL_TESTING_COL_MAP
    },
    "5_fan_motor_assembly": {
        "rows": FAN_MOTOR_ASSY_ROW_MAP,
        "cols": FAN_MOTOR_ASSY_COL_MAP
    },
    "6_balancing": {
        "rows": BALANCING_ROW_MAP,
        "cols": BALANCING_COL_MAP
    },
    "7_fms": {
        "rows": FMS_ROW_MAP,
        "cols": FMS_COL_MAP
    },
    "8_ep6_firewall_startup": {
        "rows": FIREWALL_ROW_MAP,
        "cols": FIREWALL_COL_MAP
<<<<<<< HEAD
=======
    },
    "2_dlt": {
        "rows": DLT_ROW_MAP,
        "cols": DLT_COL_MAP
    },
    "fan_motor_and_balancing1": {
        "rows": FAN_MOTOR_EP6_90_ROW_MAP,
        "cols": FAN_MOTOR_EP6_90_COL_MAP
    },
    "fms_assembly": {
        "rows": FMS_ASSEMBLY_90_ROW_MAP,
        "cols": FMS_ASSEMBLY_90_COL_MAP
>>>>>>> 630d398a76bf63b4cad802fe76af1d6428f1fa40
    }
}


# ---------------------------------------------------------
# 4. UNIVERSAL MAPPING FUNCTION
# ---------------------------------------------------------

def get_cell_address(checklist_slug, sequence_num, field_id):
    """Returns exact cell like 'F10' based on fully hardcoded maps."""
    config = CHECKLIST_REGISTRY.get(checklist_slug)
    if not config:
        return None

    # Get the specific column map for this sheet
    col_map = config.get("cols")
    row_map = config.get("rows")

    col = col_map.get(str(sequence_num))
    row = row_map.get(field_id)
    
    if col and row:
        return f"{col}{row}"
    return None