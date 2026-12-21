"""Parser for Washing Machine (011-300) device type."""
from typing import Dict
from ..const import asko_wm_error_map

from .base import BaseDeviceParser, DeviceAttribute

class WashingMachineAskoParser(BaseDeviceParser):
    """Parser for Washing Machine 027-300 device type."""
        
    @property
    def device_type(self) -> str:
        return "027"
        
    @property
    def feature_code(self) -> str:
        return ""
        
    @property
    def attributes(self) -> Dict[str, DeviceAttribute]:
        return {
            "DelayEndTime_7s": DeviceAttribute(
                    key="DelayEndTime_7s",
                    name="结束于",
                    attr_type="Enum",
                    step=1,
                    read_write="RW"
                ),
              "f_water_consumption": DeviceAttribute(
                    key="f_water_consumption",
                    name="总水耗",
                    attr_type="Enum",
                    step=1,
                    read_write="RW"
                ),
                "f_power_consumption": DeviceAttribute(
                    key="f_power_consumption",
                    name="电量累积消耗值",
                    attr_type="Number",
                    read_write="R"
                ),
            "stop": DeviceAttribute(
                key="stop",
                name="停止",
                attr_type="Enum",
                step=1,
                read_write="RW"
            ),
            "run": DeviceAttribute(
                    key="run",
                    name="启动",
                    attr_type="Enum",
                    step=1,
                    read_write="RW"

                ),
            "pause": DeviceAttribute(
                key="pause",
                name="暂停",
                attr_type="Enum",
                step=1,
                read_write="RW"

            ),
            "Status": DeviceAttribute(
                key="Status",
                name="机器状态",
                attr_type="Enum",
                step=1,
                value_range="0,1,2,3,4,5,6,7",
                value_map={
                    "0": "Standby",
                    "1": "Error",
                    "2": "Production",
                    "3": "Service",
                    "4": "Program Select",
                    "5": "Add Clothes",
                    "6": "Running",
                    "7": "Pause",
                },
                read_write="R"
            ),
            # "Actions": DeviceAttribute(
            #     key="Actions",
            #     name="启动/暂停/关机",
            #     attr_type="Enum",
            #     step=1,
            #     value_range="0,1,2,3",
            #     value_map={
            #         "0": "reserved",
            #         "1": "poweroff",
            #         "2": "startrun",
            #         "3": "pause"
            #     },
            #     read_write="RW"
            # ),
            "Selected_program_id_status": DeviceAttribute(
                key="Selected_program_id_status",
                name="程序名称",
                attr_type="Enum",
                step=1,
                value_range="0~999",
                value_map={
                    "0": "None"
                },
                read_write="R"
            ),
            "Selected_program_remaining_time_in_minutes": DeviceAttribute(
                key="Selected_program_remaining_time_in_minutes",
                name="剩余时间",
                attr_type="Number",
                step=1,
                value_range="0~1440",
                read_write="R"
            ),
            # "Electricit_consumption_int": DeviceAttribute(
            #     key="Electricit_consumption_int",
            #     name="总能耗",
            #     attr_type="Number",
            #     step=1,
            #     value_range="0~1440",
            #     read_write="R"
            # ),
            # "Water_consumption_int": DeviceAttribute(
            #     key="Water_consumption_int",
            #     name="总水量",
            #     attr_type="Number",
            #     step=1,
            #     value_range="0~1440",
            #     read_write="R"
            # ),
            "Auto_dose_system_setting_status": DeviceAttribute(
                key="Auto_dose_system_setting_status",
                name="自动投放",
                attr_type="Enum",
                step=0,
                value_range="0,1",
                value_map={
                    "0": "Not available",
                    "1": "close",
                    "2": "open",
                    "3": "close",
                },
                read_write="R"
            ),
            "ADS_Settings_Current_Program_Detergent_setting_status": DeviceAttribute(
                key="ADS_Settings_Current_Program_Detergent_setting_status",
                name="洗涤剂用量",
                attr_type="Enum",
                step=1,
                value_range="0,1,2,3,4",
                value_map={
                    "0": "Off",
                    "1": "auto",
                    "2": "less",
                    "3": "middle",
                    "4": "more"
                },
                read_write="RW"
            ),
            "ADS_Settings_Current_Program_Softener_setting_status": DeviceAttribute(
                key="ADS_Settings_Current_Program_Softener_setting_status",
                name="柔顺剂用量",
                attr_type="Enum",
                step=1,
                value_range="0,1,2,3,4",
                value_map={
                    "0": "close",
                    "1": "auto",
                    "2": "less",
                    "3": "middle",
                    "4": "more"
                },
                read_write="RW"
            ),
            "error_code": DeviceAttribute(
                key="error_code",
                name="错误信息",
                attr_type="Enum",
                step=1,
                value_range="0,1,2,3,4,5,6,7,8,9",
                value_map=asko_wm_error_map,
                read_write="R"
            ),
            "Selected_program_washing_spin_speed_rpm_status": DeviceAttribute(
                key="Selected_program_washing_spin_speed_rpm_status",
                name="转速",
                attr_type="Enum",
                step=1,
                value_range="0,1,2,3,4,5,6,7,8,9,10",
                value_map={
                    "0": "None",
                    "1": "0",
                    "2": "Reserved",
                    "3": "600",
                    "4": "700",
                    "5": "800",
                    "6": "400",
                    "7": "1000",
                    "8": "1200",
                    "9": "1400",
                    "10": "1600"
                },
                read_write="R"
            ),
                "Error_1": DeviceAttribute(
                    key="Error_1",
                    attr_type="Number",
                    name="Open or short circuited connection on temperature sensor",
                    read_write="R",
                ),
                "Error_2": DeviceAttribute(
                    key="Error_2",
                    attr_type="Number",
                    name="Door lock connection is open",
                    read_write="R",
                ),
                "Error_3": DeviceAttribute(
                    key="Error_3",
                    attr_type="Number",
                    name="Water level is not reached",
                    read_write="R",
                ),
                "Error_4": DeviceAttribute(
                    key="Error_4",
                    attr_type="Number",
                    name="",
                    read_write="R",
                ),
                "Error_5": DeviceAttribute(
                    key="Error_5",
                    attr_type="Number",
                    name="",
                    read_write="R",
                ),
                "Error_6": DeviceAttribute(
                    key="Error_6",
                    attr_type="Number",
                    name="Heater defect / Target temperature cannot be reache",
                    read_write="R",
                ),
                "Error_7": DeviceAttribute(
                    key="Error_7",
                    attr_type="Number",
                    name="Water level does not reach empty level",
                    read_write="R",
                ),
                "Error_8": DeviceAttribute(
                    key="Error_8",
                    attr_type="Number",
                    name="Maximum spin speed is not reached",
                    read_write="R",
                ),
                "Error_9": DeviceAttribute(
                    key="Error_9",
                    attr_type="Number",
                    name="Water leakage detected",
                    read_write="R",
                ),
                "Error_10": DeviceAttribute(
                    key="Error_10",
                    attr_type="Number",
                    name="Water sensor signal is not recognized or it is out of range",
                    read_write="R",
                ),
                "Error_11": DeviceAttribute(
                    key="Error_11",
                    attr_type="Number",
                    name="Overflow",
                    read_write="R",
                ),
                "Error_12": DeviceAttribute(
                    key="Error_12",
                    attr_type="Number",
                    name="E12-ALL E12 errors",
                    read_write="R",
                ),
                "Error_13": DeviceAttribute(
                    key="Error_13",
                    attr_type="Number",
                    name="Unbalance failur",
                    read_write="R",
                ),
                "Error_14": DeviceAttribute(
                    key="Error_14",
                    attr_type="Number",
                    name="",
                    read_write="R",
                ),
                "Error_15": DeviceAttribute(
                    key="Error_15",
                    attr_type="Number",
                    name="Circular pump error",
                    read_write="R",
                ),
                "Error_16": DeviceAttribute(
                    key="Error_16",
                    attr_type="Number",
                    name="Error_16",
                    read_write="R",
                ),
                "Error_17": DeviceAttribute(
                    key="Error_17",
                    attr_type="Number",
                    name="Error_17",
                    read_write="R",
                ),
                "Error_18": DeviceAttribute(
                    key="Error_18",
                    attr_type="Number",
                    name="No communication UI and PMCU",
                    read_write="R",
                ),
                "Error_19": DeviceAttribute(
                    key="Error_19",
                    attr_type="Number",
                    name="Error_19",
                    read_write="R",
                ),
                "Error_20": DeviceAttribute(
                    key="Error_20",
                    attr_type="Number",
                    name="Error_20",
                    read_write="R",
                ),
                 "Error_21": DeviceAttribute(
                    key="Error_21",
                    attr_type="Number",
                    name="Error_21",
                    read_write="R",
                ),
                "Error_22": DeviceAttribute(
                    key="Error_22",
                    attr_type="Number",
                    name="Door lock defect - doorcannot be locked",
                    read_write="R",
                ),
                "Error_23": DeviceAttribute(
                    key="Error_23",
                    attr_type="Number",
                    name="Door lock defect - door cannot be unlocked",
                    read_write="R",
                ),
                "Error_24": DeviceAttribute(
                    key="Error_24",
                    attr_type="Number",
                    name="Error_24",
                    read_write="R",
                ),
                "Error_25": DeviceAttribute(
                    key="Error_25",
                    attr_type="Number",
                    name="Error_25",
                    read_write="R",
                ),
                "Error_26": DeviceAttribute(
                    key="Error_26",
                    attr_type="Number",
                    name="Door lock - Current limit reached",
                    read_write="R",
                ),
                "Error_27": DeviceAttribute(
                    key="Error_27",
                    attr_type="Number",
                    name="Error_27",
                    read_write="R",
                ),
                "Error_28": DeviceAttribute(
                    key="Error_28",
                    attr_type="Number",
                    name="Error_28",
                    read_write="R",
                ),
                "Error_29": DeviceAttribute(
                    key="Error_29",
                    attr_type="Number",
                    name="Error_29",
                    read_write="R",
                ),   
                "Error_30": DeviceAttribute(
                    key="Error_25",
                    attr_type="Number",
                    name="Error_30",
                    read_write="R",
                ),
                "Error_31": DeviceAttribute(
                    key="Error_26",
                    attr_type="Number",
                    name="Error_31",
                    read_write="R",
                ),
                "Error_32": DeviceAttribute(
                    key="Error_32",
                    attr_type="Number",
                    name="Error_32",
                    read_write="R",
                ),
                "Error_33": DeviceAttribute(
                    key="Error_33",
                    attr_type="Number",
                    name="Error_33",
                    read_write="R",
                ),
                "Error_34": DeviceAttribute(
                    key="Error_34",
                    attr_type="Number",
                    name="Error_34",
                    read_write="R",
                ),  
                "Error_35": DeviceAttribute(
                    key="Error_35",
                    attr_type="Number",
                    name="Error_35",
                    read_write="R",
                ),
                "Error_36": DeviceAttribute(
                    key="Error_36",
                    attr_type="Number",
                    name="No communication UI and PMCU",
                    read_write="R",
                ),            
            # "t_work_mode": DeviceAttribute(
            #     key="t_work_mode",
            #     name="洗涤模式",
            #     attr_type="Enum",
            #     step=1,
            #     value_range="0,1,2,3,4,5,6,7",
            #     value_map={
            #         "0": "标准洗",
            #         "1": "快速洗",
            #         "2": "轻柔洗",
            #         "3": "强力洗",
            #         "4": "羊毛洗",
            #         "5": "儿童洗",
            #         "6": "除菌洗",
            #         "7": "筒自洁"
            #     },
            #     read_write="RW"
            # ),
            # "t_water_level": DeviceAttribute(
            #     key="t_water_level",
            #     name="水位选择",
            #     attr_type="Enum",
            #     step=1,
            #     value_range="0,1,2,3,4",
            #     value_map={
            #         "0": "低",
            #         "1": "中低",
            #         "2": "中",
            #         "3": "中高",
            #         "4": "高"
            #     },
            #     read_write="RW"
            # ),
            # "t_spin_speed": DeviceAttribute(
            #     key="t_spin_speed",
            #     name="转速选择",
            #     attr_type="Enum",
            #     step=1,
            #     value_range="0,1,2,3,4",
            #     value_map={
            #         "0": "无",
            #         "1": "400转",
            #         "2": "800转",
            #         "3": "1200转",
            #         "4": "1400转"
            #     },
            #     read_write="RW"
            # ),
            # "t_running_status": DeviceAttribute(
            #     key="t_running_status",
            #     name="运行状态",
            #     attr_type="Enum",
            #     step=1,
            #     value_range="0,1,2,3,4,5",
            #     value_map={
            #         "0": "待机",
            #         "1": "运行中",
            #         "2": "暂停",
            #         "3": "完成",
            #         "4": "故障",
            #         "5": "进水"
            #     },
            #     read_write="R"
            # ),

            # "t_total_time": DeviceAttribute(
            #     key="t_total_time",
            #     name="总时间",
            #     attr_type="Number",
            #     step=1,
            #     value_range="0~1440",
            #     read_write="R"
            # ),
            # "t_door_status": DeviceAttribute(
            #     key="t_door_status",
            #     name="门状态",
            #     attr_type="Enum",
            #     step=1,
            #     value_range="0,1",
            #     value_map={
            #         "0": "关闭",
            #         "1": "打开"
            #     },
            #     read_write="R"
            # ),
            # "t_program_stage": DeviceAttribute(
            #     key="t_program_stage",
            #     name="程序阶段",
            #     attr_type="Enum",
            #     step=1,
            #     value_range="0,1,2,3,4,5,6,7,8,9,10",
            #     value_map={
            #         "0": "待机",
            #         "1": "预洗",
            #         "2": "主洗",
            #         "3": "漂洗",
            #         "4": "脱水",
            #         "5": "完成",
            #         "6": "排水",
            #         "7": "进水",
            #         "8": "加热",
            #         "9": "浸泡",
            #         "10": "其他"
            #     },
            #     read_write="R"
            # ),
            # "t_current_power": DeviceAttribute(
            #     key="t_current_power",
            #     name="当前功率",
            #     attr_type="Number",
            #     step=1,
            #     value_range="0~3000",
            #     read_write="R"
            # ),
            # "f_water_consumption": DeviceAttribute(
            #     key="f_water_consumption",
            #     name="用水量",
            #     attr_type="Number",
            #     step=1,
            #     value_range="0~100",
            #     read_write="R"
            # ),
            # "AutoDose": DeviceAttribute(
            #     key="AutoDose",
            #     name="建议重量",
            #     attr_type="Number",
            #     step=0.1,
            #     value_range="0~10",
            #     read_write="R"
            # ),
            # "f_energy_label": DeviceAttribute(
            #     key="f_energy_label",
            #     name="能源标签",
            #     attr_type="Enum",
            #     step=1,
            #     value_range="0,1,2,3,4,5",
            #     value_map={
            #         "0": "A+++",
            #         "1": "A++",
            #         "2": "A+",
            #         "3": "A",
            #         "4": "B",
            #         "5": "C"
            #     },
            #     read_write="R"
            # ),


        }
