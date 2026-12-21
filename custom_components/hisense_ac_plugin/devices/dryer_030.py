"""Parser for Dishwasher 015 device type."""
import logging
from typing import Dict
from ..const import dryer_error_dict

from .base import BaseDeviceParser, DeviceAttribute
_LOGGER = logging.getLogger(__name__)

class Dryer030Parser(BaseDeviceParser):
    """Parser for Dryer 030 device type."""

    @property
    def device_type(self) -> str:
        return "030"

    @property
    def feature_code(self) -> str:
        return ""

    @property
    def attributes(self) -> Dict[str, DeviceAttribute]:
        if not hasattr(self, '_attributes'):
            self._attributes = {
              "Electricit_consumption_int": DeviceAttribute(
                    key="Electricit_consumption_int",
                    name="电量累积消耗值",
                    attr_type="Number",
                    read_write="R"
                ),
                "power": DeviceAttribute(
                    key="power",
                    name="开关",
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
                "Actions": DeviceAttribute(
                    key="Actions",
                    name="启动",
                    value_map={
                        "1": "poweroff",
                        "2": "startrun",
                        "3": "pause",
                        "4": "stoprunning",
                    },
                    attr_type="Enum",
                    step=1,
                    read_write="RW"

                ),
                "Selected_program_ID": DeviceAttribute(
                    key="Selected_program_ID",
                    name="程序",
                    attr_type="Enum",
                    step=1,
                    value_range="",
                    value_map={

                    },
                    read_write="RW"
                ),
                "Child_lock": DeviceAttribute(
                    key="Child_lock",
                    name="童锁",
                    attr_type="Enum",
                    read_write="RW",
                    value_map={
                        "0": "Disable",
                        "1": "Enable",
                    }
                ),
                # "Spin_speed_rpm": DeviceAttribute(
                #     key="Spin_speed_rpm",
                #     name="转速",
                #     attr_type="Number",
                # ),
                "Selected_program_remaining_time_in_minutes": DeviceAttribute(
                    key="Selected_program_remaining_time_in_minutes",
                    name="剩余时间（分钟）",
                    attr_type="Number",
                ),
                "Selected_programduration_inminutes": DeviceAttribute(
                    key="Selected_programduration_inminutes",
                    name="剩余时间（分钟）",
                    attr_type="Number",
                ),
                "Selected_programremaining_time_inminutes": DeviceAttribute(
                    key="Selected_programremaining_time_inminutes",
                    name="剩余时间（分钟）",
                    attr_type="Number",
                ),
                "DelayEndTime_Hour": DeviceAttribute(
                    key="DelayEndTime_Hour",
                    name="预约结束时间（小时）",
                    attr_type="Number",
                    step=1,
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
                "DelayEndTime_Minute": DeviceAttribute(
                    key="DelayEndTime_Minute",
                    name="预约结束时间（分钟）",
                    attr_type="Number",
                    step=1,

                    read_write="RW",
                ),
                "dry_level_new": DeviceAttribute(
                    key="dry_level_new",
                    name="烘干等级",
                    attr_type="Enum",
                    step=1,
                    value_map={
                        "1": "即穿",
                        "2": "即熨",
                        "3": "即存",
                        "4": "即穿+",
                        "5": "即熨+",
                        "6": "即存+"
                    },
                    read_write="RW",
                ),
                "energy": DeviceAttribute(
                    key="energy",
                    name="能耗",
                    attr_type="Number",
                ),

                "machine_status": DeviceAttribute(
                    key="machine_status",
                    attr_type="Enum",
                    name="状态",
                    value_map={
                        "0": "Standby",
                        "1": "Open",
                        "2": "Running",
                        "3": "Pause",
                        "4": "Error"
                    },
                    read_write="R",
                ),
                "error_code": DeviceAttribute(
                    key="error_code",
                    attr_type="Number",
                    name="错误",
                    value_map=dryer_error_dict,
                    read_write="R",

                ),

            }
        return self._attributes

    @attributes.setter
    def attributes(self, value: Dict[str, DeviceAttribute]):
        self._attributes = value

    def remove_attribute(self, key: str) -> None:
        """移除指定的属性"""
        if key in self.attributes:
            del self.attributes[key]

    def update_attribute(self, key: str, value: DeviceAttribute) -> None:
        self.attributes[key] = value




    # "0": "床品",
    # "1": "衬衫衣物",
    # "2": "化纤衣物",
    # "3": "快速29'",
    # "4": "轻柔烘",
    # "5": "智能烘",
    # "6": "强力干燥59'",
    # "7": "运动服",
    # "8": "羽绒",
    # "9": "宠物",
    # "10": "牛仔衣物",
    # "11": "毛巾",
    # "12": "离子清新",
    # "13": "羊毛支架烘",
    # "14": "定时烘",
    # "15": "暖风",
    # "16": "抗敏护理",
    # "17": "婴幼护理",
    # "18": "节能棉麻",
    # "19": "棉质衣物",
    # 0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19