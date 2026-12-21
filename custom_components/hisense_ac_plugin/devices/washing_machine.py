"""Parser for Washing Machine (011-300) device type."""
from typing import Dict
from ..const import wm_error_dict
from .base import BaseDeviceParser, DeviceAttribute

class WashingMachineParser(BaseDeviceParser):
    """Parser for Washing Machine 027-300 device type."""
        
    @property
    def device_type(self) -> str:
        return "025"
        
    @property
    def feature_code(self) -> str:
        return "1wj100900v0w"
        
    @property
    def attributes(self) -> Dict[str, DeviceAttribute]:
        return {
              "f_power_consumption": DeviceAttribute(
                    key="f_power_consumption",
                    name="电量累积消耗值",
                    attr_type="Number",
                    read_write="R"
                ),
            "power": DeviceAttribute(
                key="power",
                name="总能耗",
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
            "pause": DeviceAttribute(
                key="pause",
                name="暂停",
                attr_type="Enum",
                step=1,
                read_write="RW"

            ),
            "machine_status": DeviceAttribute(
                key="machine_status",
                name="机器状态",
                attr_type="Enum",
                step=1,
                value_range="0,1,2,3,4,5",
                value_map={
                    "0": "Standby",
                    "1": "Open",
                    "2": "Running",
                    "3": "Pause",
                    "4": "Error",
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
            "Selected_program_ID": DeviceAttribute(
                key="Selected_program_ID",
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
            "Electricit_consumption_int": DeviceAttribute(
                key="Electricit_consumption_int",
                name="总能耗",
                attr_type="Number",
                step=1,
                value_range="0~1440",
                read_write="R"
            ),
            "Water_consumption_int": DeviceAttribute(
                key="Water_consumption_int",
                name="总水量",
                attr_type="Number",
                step=1,
                value_range="0~1440",
                read_write="R"
            ),
            "AutoDose": DeviceAttribute(
                key="AutoDose",
                name="自动投放",
                attr_type="Enum",
                step=0,
                value_range="0,1",
                value_map={
                    "0": "close",
                    "1": "open",
                },
                read_write="R"
            ),
            "Detergent": DeviceAttribute(
                key="Detergent",
                name="洗涤剂用量",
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
            "Softener": DeviceAttribute(
                key="Softener",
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
                value_map=wm_error_dict,
                read_write="R"
            ),
            "Spin_speed_rpm": DeviceAttribute(
                key="Spin_speed_rpm",
                name="转速",
                attr_type="Enum",
                step=1,
                value_range="0,2,3,4,6,8,9,10,12,14,16",
                value_map={
                    "0": "0",
                    "2": "200",
                    "3": "300",
                    "4": "400",
                    "6": "600",
                    "8": "800",
                    "9": "900",
                    "10": "1000",
                    "12": "1200",
                    "14": "1400",
                    "16": "1600"
                },
                read_write="R"
            ),
            "DelayEndTime": DeviceAttribute(
                key="DelayEndTime",
                name="预约结束时间（小时）",
                attr_type="Number",
                step=1,
                value_range="0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23",
                value_map={
                    "0": "0",
                    "1": "1",
                    "2": "2",
                    "3": "3",
                    "4": "4",
                    "5": "5",
                    "6": "6",
                    "7": "7",
                    "8": "8",
                    "9": "9",
                    "10": "10",
                    "11": "11",
                    "12": "12",
                    "13": "13",
                    "14": "14",
                    "15": "15",
                    "16": "16",
                    "17": "17",
                    "18": "18",
                    "19": "19",
                    "20": "20",
                    "21": "21",
                    "22": "22",
                    "23": "23",
                },
                read_write="RW",
            ),
            "DelayEndTime_7s": DeviceAttribute(
                key="DelayEndTime_7s",
                name="预约结束时间（小时）",
                attr_type="Number",
                step=1,
                value_range="0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23",
                value_map={
                    "0": "0",
                    "1": "1",
                    "2": "2",
                    "3": "3",
                    "4": "4",
                    "5": "5",
                    "6": "6",
                    "7": "7",
                    "8": "8",
                    "9": "9",
                    "10": "10",
                    "11": "11",
                    "12": "12",
                    "13": "13",
                    "14": "14",
                    "15": "15",
                    "16": "16",
                    "17": "17",
                    "18": "18",
                    "19": "19",
                    "20": "20",
                    "21": "21",
                    "22": "22",
                    "23": "23",
                },
                read_write="RW",
            ),
            # "DelayEndTime_Minute": DeviceAttribute(
            #     key="DelayEndTime_Minute",
            #     name="预约结束时间（分钟）",
            #     attr_type="Number",
            #     step=1,
            #     value_range="0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31,32,33,34,35,36,37,38,39,40,41,42,43,44,45,46,47,48,49,50,51,52,53,54,55,56,57,58,59",
            #     value_map={
            #         "0": "0",
            #         "1": "1",
            #         "2": "2",
            #         "3": "3",
            #         "4": "4",
            #         "5": "5",
            #         "6": "6",
            #         "7": "7",
            #         "8": "8",
            #         "9": "9",
            #         "10": "10",
            #         "11": "11",
            #         "12": "12",
            #         "13": "13",
            #         "14": "14",
            #         "15": "15",
            #         "16": "16",
            #         "17": "17",
            #         "18": "18",
            #         "19": "19",
            #         "20": "20",
            #         "21": "21",
            #         "22": "22",
            #         "23": "23",
            #         "24": "24",
            #         "25": "25",
            #         "26": "26",
            #         "27": "27",
            #         "28": "28",
            #         "29": "29",
            #         "30": "30",
            #         "31": "31",
            #         "32": "32",
            #         "33": "33",
            #         "34": "34",
            #         "35": "35",
            #         "36": "36",
            #         "37": "37",
            #         "38": "38",
            #         "39": "39",
            #         "40": "40",
            #         "41": "41",
            #         "42": "42",
            #         "43": "43",
            #         "44": "44",
            #         "45": "45",
            #         "46": "46",
            #         "47": "47",
            #         "48": "48",
            #         "49": "49",
            #         "50": "50",
            #         "51": "51",
            #         "52": "52",
            #         "53": "53",
            #         "54": "54",
            #         "55": "55",
            #         "56": "56",
            #         "57": "57",
            #         "58": "58",
            #         "59": "59",
            #     },
            #     read_write="RW",
            # ),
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
