"""Parser for Dishwasher 015 device type."""
import logging
from typing import Dict
from ..const import asko_td_error_map

from .base import BaseDeviceParser, DeviceAttribute
_LOGGER = logging.getLogger(__name__)

class Dryer032Parser(BaseDeviceParser):
    """Parser for Dryer 032 device type."""

    @property
    def device_type(self) -> str:
        return "032"

    @property
    def feature_code(self) -> str:
        return ""

    @property
    def attributes(self) -> Dict[str, DeviceAttribute]:
        if not hasattr(self, '_attributes'):
            self._attributes = {
                "f_power_consumption": DeviceAttribute(
                    key="f_power_consumption",
                    name="电量累积消耗值",
                    attr_type="Number",
                    read_write="R"
                ),
                "DelayEndTime_7s": DeviceAttribute(
                    key="DelayEndTime_7s",
                    name="结束于",
                    attr_type="Enum",
                    step=1,
                    read_write="RW"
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
                # "Actions": DeviceAttribute(
                #     key="Actions",
                #     name="启动",
                #     value_map={
                #         "1": "poweroff",
                #         "2": "startrun",
                #         "3": "pause"
                #     },
                #     attr_type="Enum",
                #     step=1,
                #     read_write="RW"
                #
                # ),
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

                "Selected_programremaining_time_inminutes": DeviceAttribute(
                    key="Selected_programremaining_time_inminutes",
                    name="剩余时间（分钟）",
                    attr_type="Number",

                ),
                "delay": DeviceAttribute(
                    key="delay",
                    name="延迟",
                    attr_type="Number",
                    step=1,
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
                # "energy": DeviceAttribute(
                #     key="energy",
                #     name="能耗",
                #     attr_type="Number",
                # ),

                "Appliance_status": DeviceAttribute(
                    key="machine_status",
                    attr_type="Enum",
                    name="状态",
                    value_map={
                        "0": "Standby",
                        "1": "Error",
                        "2": "Production",
                        "3": "Service",
                        "4": "Power failure",
                        "5": "Power off",
                        "6": "Program select",
                        "7": "Running",
                        "8": "Pause",
                        "9": "Program cancel",
                        "10": "Program End",
                        "11": "User set menu",

                    },
                    read_write="R",
                ),
                "error_code": DeviceAttribute(
                    key="error_code",
                    name="错误信息",
                    attr_type="Enum",
                    step=1,
                    value_range="0,1,2,3,4,5,6,7,8,9",
                    value_map=asko_td_error_map,
                    read_write="R"
                ),
                "Error_0": DeviceAttribute(
                    key="Error_0",
                    attr_type="Number",
                    name="ROM / EEPROM / FLASH / LCD",
                    read_write="R",
                ),
                "Error_1": DeviceAttribute(
                    key="Error_1",
                    attr_type="Number",
                    name="NTC",
                    read_write="R",
                ),
                "Error_2": DeviceAttribute(
                    key="Error_2",
                    attr_type="Number",
                    name="Communication PB/UI",
                    read_write="R",
                ),
                "Error_3": DeviceAttribute(
                    key="Error_3",
                    attr_type="Number",
                    name="Pump/Float switch",
                    read_write="R",
                ),
                "Error_4": DeviceAttribute(
                    key="Error_4",
                    attr_type="Number",
                    name="Overheating of heat pump",
                    read_write="R",
                ),
                "Error_5": DeviceAttribute(
                    key="Error_5",
                    attr_type="Number",
                    name="Maximum program time",
                    read_write="R",
                ),
                "Error_6": DeviceAttribute(
                    key="Error_6",
                    attr_type="Number",
                    name="Class B - relay failure",
                    read_write="R",
                ),
                "Error_7": DeviceAttribute(
                    key="Error_7",
                    attr_type="Number",
                    name="Class B - door failure",
                    read_write="R",
                ),
                "Error_8": DeviceAttribute(
                    key="Error_8",
                    attr_type="Number",
                    name="Class B - buttons failure",
                    read_write="R",
                ),
                "Error_9": DeviceAttribute(
                    key="Error_9",
                    attr_type="Number",
                    name="SW is not compatible",
                    read_write="R",
                ),
                "Error_10": DeviceAttribute(
                    key="Error_10",
                    attr_type="Number",
                    name="error",
                    read_write="R",
                ),
                "Error_11": DeviceAttribute(
                    key="Error_11",
                    attr_type="Number",
                    name="Communication motor/PB",
                    read_write="R",
                ),
                "Error_12": DeviceAttribute(
                    key="Error_12",
                    attr_type="Number",
                    name="Wifi- HEIDI number (pre-sent)",
                    read_write="R",
                ),
                "Error_13": DeviceAttribute(
                    key="Error_13",
                    attr_type="Number",
                    name="Wifi- HEIDI number(requested)",
                    read_write="R",
                ),
                "Error_14": DeviceAttribute(
                    key="Error_14",
                    attr_type="Number",
                    name="Frequency value 50/60Hz",
                    read_write="R",
                ),
                "Error_15": DeviceAttribute(
                    key="Error_15",
                    attr_type="Number",
                    name="Voltage check 0 > 260V or U < 180V",
                    read_write="R",
                ),
                "Error_16": DeviceAttribute(
                    key="Error_16",
                    attr_type="Number",
                    name="Voltage check 180V < U < 200V",
                    read_write="R",
                ),
                "Error_17": DeviceAttribute(
                    key="Error_17",
                    attr_type="Number",
                    name="Wifi module present - Connection of Wifi module and UI is checked.",
                    read_write="R",
                ),
                "Error_18": DeviceAttribute(
                    key="Error_18",
                    attr_type="Number",
                    name="Steam heater overheat - Temperature on NTC3 reached higher temperature as set Steam_Heater_LimitTemp.",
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

    # "0": "AI Dry",
    # "1": "Allergy Care",
    # "2": "Ion Refresh",
    # "3": "Sportswear'",
    # "4": "Towels",
    # "5": "Duvet",
    # "6": "Time Dry",
    # "7": "Cotton",
    # "8": "Baby Care",
    # "9": "Synthetics",
    # "10": "Wool",
    # "11": "Delcates",
    # "12": "Quick 30'",
    # "13": "Rack Dry",
    # "14": "Shirts",
    # "15": "Bedding",
    # "16": "Denim",
    # "17": "Warm Dry",
    # "18": "Cool Air",
    # "19": "Power Speed 79'",
    # 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19