"""API client for Hisense ConnectLife."""
from __future__ import annotations

import logging
import json
import time
import uuid
import hashlib
import base64
from typing import Any, Dict, List, Callable
import zoneinfo
from datetime import datetime, timedelta
import pytz
import re
import hmac
import aiohttp
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.update_coordinator import UpdateFailed

from .const import (
    API_BASE_URL,
    API_DEVICE_LIST,
    API_GET_PROPERTY_LTST,
    API_QUERY_STATIC_DATA,
    API_DEVICE_CONTROL,
    API_PROGRAM_LIST,
    API_PROGRAM_LIST_G,
    API_PROGRAM_LIST_NAME_G,
    API_STATIC_PROPERTY,
    API_PU_PROPERTY,
    StatusKey,
    CLIENT_ID,
    CLIENT_SECRET,
    DeviceType,
    DEVICE_TYPES, DOMAIN, API_GET_HOUR_POWER, API_SELF_CHECK,
    API_GET_ENERGY_CONSUMPTION,
    API_GET_BRAND_PUID,
    API_GET_APPLIANCES
)
from .devices.base import DeviceAttribute
from .devices.bean_008_399 import Split008399Parser
from .oauth2 import OAuth2Session
from .websocket import HisenseWebSocket
from .devices import get_device_parser, BaseBeanParser, BaseDeviceParser, SplitWater035699Parser, WindowAC008399Parser, \
    Humidity007Parser, \
    Split006299Parser, Humidity007499Parser, SplitAC009199Parser, DishWasherParser, Dryer030Parser, Dryer032Parser, WashingMachineParser, WashingMachineAskoParser
from .models import DeviceInfo, HisenseApiError

_LOGGER = logging.getLogger(__name__)

class HisenseApiClient:
    """Hisense API client."""

    def __init__(
        self,
        hass: HomeAssistant,
        oauth_session: OAuth2Session,
    ) -> None:
        """Initialize API client."""
        self.failed_data: dict[str, list[str]] = {}
        self.hass = hass
        self.oauth_session = oauth_session
        self.session = oauth_session.session
        self._devices: dict[str, DeviceInfo] = {}
        self.parsers: dict[str, BaseDeviceParser] = {}
        self.static_data: dict[str, Any] = {}
        self._status_callbacks: dict[str, Callable[[dict[str, Any]], None]] = {}
        self._websocket: HisenseWebSocket | None = None
        self._source_id: str | None = None
        self.programs: dict[str, Any] = {}  
        self.g_td_programs: dict[str, Any] = {}  
        self._startup_time: datetime = datetime.now()  # 记录程序启动时间
        self.energy_storage = {
            "cumulative_consumption": {},
            "last_consumption": {},
            "program_end": set(),
            "last_program_phase": {}
        }  # 能耗存储
        self.water_storage = {
            "cumulative_consumption": {},
            "last_consumption": {},
            "program_end": set(),
            "last_program_phase": {}
        }  # 水耗存储

        hass.data[f"{DOMAIN}.translations"] = {}
        supported_langs = ["en", "zh-Hans"]
        for lang in supported_langs:
            try:
                # # 更新 async_get_translations 的调用
                # translations = await async_get_translations(
                #     hass,
                #     language=lang,
                #     category="sensor",
                #     integrations=DOMAIN  # 正确参数
                # )
                if lang == "zh-Hans":
                    hass.data[f"{DOMAIN}.translations"][lang] = {
                        "indoor_temperature": "室内温度",
                        "power_consumption": "能耗",
                        "indoor_humidity": "室内湿度",
                        "in_water_temp": "进水口温度",
                        "out_water_temp": "出水口温度",
                        "f_zone1water_temp1": "温区1实际值",
                        "f_zone2water_temp2": "温区2实际值",
                        "f_e_intemp": "室内温度传感器故障",
                        "f_e_incoiltemp": "室内盘管温度传感器故障",
                        "f_e_inhumidity": "室内湿度传感器故障",
                        "f_e_infanmotor": "室内风机电机运转异常故障",
                        "f_e_arkgrille": "柜机格栅保护告警",
                        "f_e_invzero": "室内电压过零检测故障",
                        "f_e_incom": "室内外通信故障",
                        "f_e_indisplay": "室内控制板与显示板通信故障",
                        "f_e_inkeys": "室内控制板与按键板通信故障",
                        "f_e_inwifi": "WIFI控制板与室内控制板通信故障",
                        "f_e_inele": "室内控制板与室内电量板通信故障",
                        "f_e_ineeprom": "室内控制板EEPROM出错",
                        "f_e_outeeprom": "室外EEPROM出错",
                        "f_e_outcoiltemp": "室外盘管温度传感器故障",
                        "f_e_outgastemp": "排气温度传感器故障",
                        "f_e_outtemp": "室外环境温度传感器故障",
                        "f_e_push": "推送故障",
                        "f_e_waterfull": "水满报警",
                        "f_e_upmachine": "室内（上部）直流风机电机运转异常故障",
                        "f_e_dwmachine": "室外（下部）直流风机电机运转异常故障",
                        "f_e_filterclean": "过滤网清洁告警",
                        "f_e_wetsensor": "湿敏传感器故障",
                        "f_e_tubetemp": "管温传感器故障",
                        "f_e_temp": "室温传感器故障",
                        "f_e_pump": "水泵故障",
                        "f_e_exhaust_hightemp": "排气温度过高",
                        "f_e_high_pressure": "高压故障",
                        "f_e_low_pressure": "低压故障",
                        "f_e_wire_drive": "通信故障",
                        "f_e_coiltemp": "盘管温度传感器故障",
                        "f_e_env_temp": "环境温度传感器故障",
                        "f_e_exhaust": "排气温度传感器故障",
                        "f_e_inwater": "进水温度传感器故障",
                        "f_e_water_tank": "水箱温度传感器故障",
                        "f_e_return_air": "回气温度传感器故障",
                        "f_e_outwater": "出水温度传感器故障",
                        "f_e_solar_temperature": "太阳能温度传感器故障",
                        "f_e_compressor_overload": "压缩机过载",
                        "f_e_excessive_current": "电流过大",
                        "f_e_fan_fault": "风机故障",
                        "f_e_displaycom_fault": "显示板通信故障",
                        "f_e_upwatertank_fault": "水箱上部温度传感器故障",
                        "f_e_downwatertank_fault": "水箱下部温度传感器故障",
                        "f_e_suctiontemp_fault": "吸气温度传感器故障",
                        "f_e_e2data_fault": "EEPROM数据故障",
                        "f_e_drivecom_fault": "驱动板通信故障",
                        "f_e_drive_fault": "驱动板故障",
                        "f_e_returnwatertemp_fault": "回水温度传感器故障",
                        "f_e_clockchip_fault": "时钟芯片故障",
                        "f_e_eanode_fault": "电子阳极故障",
                        "f_e_powermodule_fault": "电量模块故障",
                        "f_e_fan_fault_tip": "外风机故障",
                        "f_e_pressuresensor_fault_tip": "压力传感器故障",
                        "f_e_tempfault_solarwater_tip": "太阳能水温感温故障",
                        "f_e_tempfault_mixedwater_tip": "混水感温故障",
                        "f_e_tempfault_balance_watertank_tip": "平衡水箱感温故障",
                        "f_e_tempfault_eheating_outlet_tip": "内置电加热出水感温故障",
                        "f_e_tempfault_refrigerant_outlet_tip": "冷媒出口温感故障",
                        "f_e_tempfault_refrigerant_inlet_tip": "冷媒进口温感故障",
                        "f_e_inwaterpump_tip": "内置水泵故障",
                        "f_e_outeeprom_tip": "外机EEPROM故障",
                        "quiet_mode": "静音模式",
                        "rapid_mode": "快速制热/制冷",
                        "8heat_mode": "8度制热模式",
                        "eco_mode": "节能",
                        "fan_speed_自动": "自动风",
                        "fan_speed_中风": "中速",
                        "fan_speed_高风": "高速",
                        "fan_speed_低风": "低速",
                        "t_zone1water_settemp1": "1温区设置值",
                        "t_zone2water_settemp2": "2温区设置值",
                        "STATE_CONTINUOUS": "持续",
                        "STATE_NORMAL": "手动",
                        "STATE_AUTO": "自动",
                        "STATE_DRY": "干衣",
                        "STATE_OFF": "关闭",
                        "STATE_ELECTRIC": "电加热",
                        "STATE_DUAL_MODE": "双能模式",
                        "STATE_DUAL_MODE_": "双能",
                        "STATE_DUAL_1": "快",
                        "STATE_DUAL_1_": "双能1",
                        "STATE_HEAT": "制热",
                        "STATE_COOL": "制冷",
                        "STATE_HOT_WATER_COOL": "制冷+生活热水",
                        "STATE_HOT_WATER_AUTO": "自动+生活热水",
                        "STATE_HOT_WATER": "仅生活热水",
                        "STATE_HOT_WATER_HEAT": "制热+生活热水",
                        "fan_speed_low": "低",
                        "fan_speed_high": "高",
                        # DRYER_NUMBER_TYPES translations
                        "DelayEndTime_Hour": "延迟结束时间（小时）",
                        "DelayEndTime_Minute": "延迟结束时间（分钟）",
                        # DRYER_SENSOR_TYPES translations
                        "Selected_program_ID": "程序",
                        "energy": "能耗",
                        "machine_status": "状态",
                        "Appliance_status": "状态",
                        "Selected_program_remaining_time_in_minutes": "剩余时间",
                        "error_code": "错误",
                        "Error_0": "ROM / EEPROM / FLASH / LCD",
                        "Error_1": "NTC",
                        "Error_2": "Communication PB/UI",
                        "Error_3": "Pump/Float switch",
                        "Error_4": "Overheating of heat pump",
                        "Error_5": "Maximum program time",
                        "Error_6": "Class B - relay failure",
                        "Error_7": "Class B - door failure",
                        "Error_8": "Class B - buttons failure",
                        "Error_9": "SW is not compatible",
                        "Error_10": "error",
                        "Error_11": "Communication motor/PB",
                        "Error_12": "Wifi- HEIDI number (pre-sent)",
                        "Error_13": "Wifi- HEIDI number(requested)",
                        "Error_14": "Frequency value 50/60Hz",
                        "Error_15": "Voltage check 0 > 260V or U < 180V",
                        "Error_16": "Voltage check 180V < U < 200V",
                        "Error_17": "Wifi module present - Connection of Wifi module and UI is checked.",
                        "Error_18": "Steam heater overheat - Temperature on NTC3 reached higher temperature as set Steam_Heater_LimitTemp.",
                        "washing_machine_running_status": "运行状态",
                        "washing_machine_water_consumption": "总用水量",
                        "washing_machine_energy_consumption": "总能耗",
                        "washing_machine_remaining_time": "剩余时间",
                        "washing_machine_spin_speed": "转速",
                        "asko_washing_machine_spin_speed_model": "转速",
                        "washing_machine_auto_dose": "自动投放",
                        "asko_washing_machine_auto_dose": "自动投放",
                        # 洗衣机运行阶段状态翻译
                        "NOT_AVAILABLE": "不可用",
                        "WEIGHING": "称重",
                        "PRE_WASHING": "预洗",
                        "WASHING": "洗涤",
                        "RINSING": "漂洗",
                        "SOFTEN": "柔顺",
                        "ANTI_CREASE": "防皱",
                        "SPINNING": "脱水",
                        "DRYING": "烘干",
                        "AIR": "空气洗",
                        "PROGRAM_END": "程序结束",
                        "DELAYING": "延时",
                        "AI": "AI模式",
                        "UNBALANCE": "不平衡",
                        "WIND_DRYING": "风干",
                        "PRE_SOAK": "预浸泡",
                        "PUMP_CLEAN": "泵清洁/筒自洁",
                        # 烘干机运行阶段状态翻译
                        "COOL_DOWN": "冷却",
                        "PRE_HEAT": "预热",
                        "WRINKLE_CARE": "除皱护理",
                        "washing_machine_machine_status": "状态",
                        "asko_washing_machine_machine_status": "状态",
                        "washing_machine_error_msg": "错误信息",
                        "washing_machine_detergent_dosage": "洗涤剂用量",
                        "washing_machine_softener_dosage": "柔顺剂用量",
                        "asko_washing_machine_detergent_dosage": "洗涤剂",
                        "asko_washing_machine_softener_dosage": "柔顺剂",
                        "washing_machine_program_name": "程序名称",
                        "WM_DelayEndTime_Hour": "延迟结束时间（小时）",
                        "WM_DelayEndTime_time_Hour": "结束于",
                        "DelayEndTime_time_Hour": "结束于",
                        "WM_DelayEndTime_Minute": "延迟结束时间（分钟）",
                        "power": "电源",
                        "pause": "暂停",
                        "run": "开始",
                        "start": "开始",
                        "Error_1": "温度传感器开路或短路连接",
                        "Error_2": "门锁连接开路",
                        "Error_3": "水位未达到",
                        "Error_4": "Error_4",
                        "Error_5": "Error_5",
                        "Error_6": "加热器故障/无法达到目标温度",
                        "Error_7": "水位未达到空位",
                        "Error_8": "未达到最大转速",
                        "Error_9": "检测到水泄漏",
                        "Error_10": "水传感器信号无法识别或超出范围",
                        "Error_11": "溢出",
                        "Error_12": "E12-所有E12错误",
                        "Error_13": "不平衡故障",
                        "Error_14": "Error_14",
                        "Error_15": "循环泵错误",
                        "Error_16": "Error_16",
                        "Error_17": "Error_17",
                        "Error_18": "UI和PMCU之间无通信",
                        "Error_19": "Error_19",
                        "Error_20": "Error_20",
                        "Error_21": "Error_21",
                        "Error_22": "门锁故障-门无法锁定",
                        "Error_23": "门锁故障-门无法解锁",
                        "Error_24": "Error_24",
                        "Error_25": "Error_25",
                        "Error_26": "门锁-达到电流限制",
                        "Error_27": "Error_27",
                        "Error_28": "Error_28",
                        "Error_29": "Error_29",
                        "Error_30": "Error_30",
                        "Error_31": "Error_31",
                        "Error_32": "Error_32",
                        "Error_33": "Error_33",
                        "Error_34": "Error_34",
                        "Error_35": "Error_35",
                        "Error_36": "UI和PMCU之间无通信",
                        "program_finished_title": "程序运行结束",
                        "program_finished_message": "运行结束",
                        "min": "分钟",
                        "h": "小时",
                        "offline": "脱机",
                        "Standby": "待机",
                        "Running": "运行中",
                        "Pause": "暂停中",
                        "close": "关闭",
                        "open": "开启",
                        "program_end": "程序结束",
                        "Error": "警报",
                        "less":"少",
                        "middle":"标准",
                        "more":"多",
                        "Cotton Dry": "棉麻烘",
                        "Synthetics Dry": "化纤烘",
                        "Wash&Dry": "洗烘",
                        "Steam Refresh": "蒸汽清新",
                        "Allergy Care": "防过敏",
                        "Drum Clean": "筒清洁",
                        "Cotton": "棉麻",
                        "Synthetics": "化纤",
                        "Eco 40-60": "节能40-60℃",
                        "Wool": "羊毛",
                        "Quick 15": "15′快洗",
                        "Mix": "混合",
                        "20℃": "20℃",
                        "Spin": "单脱",
                        "Allergy Steam": "防过敏蒸汽",
                        "Baby Steam Care": "婴童蒸汽护理",
                        "Dark Wash": "有色织物",
                        "Sportswear": "运动服",
                        "Down": "羽绒",
                        "Rinse+Spin": "漂脱",
                        "Silk": "丝绸",
                        "60 Wash&Dry": "60′洗烘",
                        "Cotton Color": "彩色棉麻",
                        "Shirts": "衬衣",
                        "Standard A": "标准A",
                        "Standard B": "标准B",
                        "Soak": "浸泡",
                        "Quick Wash": "快速",
                        "Heavy Wash": "强洗",
                        "Custom Program": "自编程",
                        "Delicate Wash": "轻柔洗",
                        "Fragrance Retention": "留香",
                        "Indoor Dry": "室内晾干",
                        "Second Wash": "二次清洗",
                        "Blanket": "毛毯",
                        "Underwear": "内衣",
                        "Uniform": "制服",
                        "Tub Clean 1": "漕洗净1",
                        "Tub Clean 2": "漕洗净2",
                        "Tub Clean 3": "漕洗净3",
                        "Power 49′": "强力49′",
                        "Auto": "自动",
                        "Super Clean": "超净洗",
                        "Bedding": "床品",
                        "Jeans": "牛仔",
                        "Baby Care (Top Loader)": "婴童（波轮）",
                        "Towels": "毛巾",
                        "Quiet Wash": "静音洗",
                        "Daily Wash": "日常洗",
                        "SuperSoft": "超柔",
                        "AI Smart Wash": "AI智慧洗",
                        "Power Speed 39’": "强力速洗39′",
                        "Color Wash": "护色洗",
                        "Intensive Wash": "强力洗",
                        "Hand Wash": "手洗",
                        "Pet Laundry": "宠物衣物",
                        "Full load 59": "大容量59′",
                        "95℃ Sterilize": "95℃杀菌",
                        "Normal": "标准",
                        "Night Wash": "夜间",
                        "Manual Softener": "手动柔顺剂",
                        "Fragrance Boost": "香氛增强",
                        "Premium Garments": "高级衣物",
                        "Sterilize & Deodorize": "杀菌除臭",
                        "Soak (Front Loader)": "浸泡（滚筒）",
                        "Custom Program (Front Loader)": "自编程（滚筒）",
                        "Quick Tub Clean": "快速桶清洁",
                        "3-Hour Tub Clean": "3小时桶清洁",
                        "12-Hour Tub Clean": "12小时桶清洁",
                        "Tub Dry": "桶干燥",
                        "Second Wash (Front Loader)": "二次洗（滚筒）",
                        "Towel Soft Recovery": "毛巾柔顺恢复",
                        "Room Drying": "房间晾晒",
                        "Suit": "西装",
                        "Heavy Duty": "强力去污",
                        "Sanitize": "杀菌",
                        "Whites": "白色衣物",
                        "Perm Press": "免烫",
                        "Power Rinse": "强力漂洗",
                        "Pre-Wash": "预洗",
                        "Mud Stain": "泥污",
                        "Makeup Stain": "妆渍",
                        "Food Stain": "食物渍",
                        "Sweat Stain": "汗渍",
                        "TimeDry": "定时烘干",
                        "Wash&Dry79/99": "洗烘79/99′",
                        "Plush_Toy": "毛绒玩具洗",
                        "stop": "停止",
                        "starting_in": "开始于",
                        "airing": "空气循环",
                    }
                else:
                    hass.data[f"{DOMAIN}.translations"][lang] = {
                        "indoor_temperature": "Indoor Temperature",
                        "power_consumption": "Power Consumption",
                        "indoor_humidity": "Indoor Humidity",
                        "in_water_temp": "In Water Temp",
                        "out_water_temp": "Out Water Temp",
                        "f_zone1water_temp1": "Zone 1 Actual Temp",
                        "f_zone2water_temp2": "Zone 2 Actual Temp",
                        "f_e_intemp": "Indoor Temperature Sensor Fault",
                        "f_e_incoiltemp": "Indoor Coil Temperature Sensor Fault",
                        "f_e_inhumidity": "Indoor Humidity Sensor Fault",
                        "f_e_infanmotor": "Indoor Fan Motor Fault",
                        "f_e_arkgrille": "Cabinet Grill Protection Alert",
                        "f_e_invzero": "Indoor Zero Voltage Detection Fault",
                        "f_e_incom": "Indoor-Outdoor Communication Fault",
                        "f_e_indisplay": "Indoor Display Board Communication Fault",
                        "f_e_inkeys": "Indoor Key Panel Communication Fault",
                        "f_e_inwifi": "WiFi Control Board Communication Fault",
                        "f_e_inele": "Indoor Power Board Communication Fault",
                        "f_e_ineeprom": "Indoor EEPROM Error",
                        "f_e_outeeprom": "Outdoor EEPROM Error",
                        "f_e_outcoiltemp": "Outdoor Coil Temperature Sensor Fault",
                        "f_e_outgastemp": "Exhaust Temperature Sensor Fault",
                        "f_e_outtemp": "Outdoor Ambient Temperature Sensor Fault",
                        "f_e_push": "Push Notification Fault",
                        "f_e_waterfull": "Tank Full Alert",
                        "f_e_upmachine": "Upper Indoor Fan Fault",
                        "f_e_dwmachine": "Lower Outdoor Fan Fault",
                        "f_e_filterclean": "Filter Clean Alert",
                        "f_e_wetsensor": "Moisture Sensor Fault",
                        "f_e_tubetemp": "Pipe Temperature Sensor Fault",
                        "f_e_temp": "Room Temperature Sensor Fault",
                        "f_e_pump": "Pump Fault",
                        "f_e_exhaust_hightemp": "Exhaust Overheating",
                        "f_e_high_pressure": "High Pressure Fault",
                        "f_e_low_pressure": "Low Pressure Fault",
                        "f_e_wire_drive": "Communication Fault",
                        "f_e_coiltemp": "Coil Temperature Sensor Fault",
                        "f_e_env_temp": "Environmental Temperature Sensor Fault",
                        "f_e_exhaust": "Exhaust Temperature Sensor Fault",
                        "f_e_inwater": "Inlet Water Temperature Sensor Fault",
                        "f_e_water_tank": "Tank Temperature Sensor Fault",
                        "f_e_return_air": "Return Air Temperature Sensor Fault",
                        "f_e_outwater": "Outlet Water Temperature Sensor Fault",
                        "f_e_solar_temperature": "Solar Temperature Sensor Fault",
                        "f_e_compressor_overload": "Compressor Overload",
                        "f_e_excessive_current": "Overcurrent",
                        "f_e_fan_fault": "Fan Fault",
                        "f_e_displaycom_fault": "Display Board Communication Fault",
                        "f_e_upwatertank_fault": "Upper Tank Temperature Sensor Fault",
                        "f_e_downwatertank_fault": "Lower Tank Temperature Sensor Fault",
                        "f_e_suctiontemp_fault": "Suction Temperature Sensor Fault",
                        "f_e_e2data_fault": "EEPROM Data Fault",
                        "f_e_drivecom_fault": "Drive Board Communication Fault",
                        "f_e_drive_fault": "Drive Board Fault",
                        "f_e_returnwatertemp_fault": "Return Water Temperature Sensor Fault",
                        "f_e_clockchip_fault": "Clock Chip Fault",
                        "f_e_eanode_fault": "Anode Fault",
                        "f_e_powermodule_fault": "Power Module Fault",
                        "f_e_fan_fault_tip": "Outdoor Fan Fault",
                        "f_e_pressuresensor_fault_tip": "Pressure Sensor Fault",
                        "f_e_tempfault_solarwater_tip": "Solar Water Sensor Fault",
                        "f_e_tempfault_mixedwater_tip": "Mixed Water Sensor Fault",
                        "f_e_tempfault_balance_watertank_tip": "Balance Tank Sensor Fault",
                        "f_e_tempfault_eheating_outlet_tip": "Electric Heater Outlet Sensor Fault",
                        "f_e_tempfault_refrigerant_outlet_tip": "Refrigerant Outlet Sensor Fault",
                        "f_e_tempfault_refrigerant_inlet_tip": "Refrigerant Inlet Sensor Fault",
                        "f_e_inwaterpump_tip": "Pump Fault",
                        "f_e_outeeprom_tip": "Outdoor EEPROM Fault",
                        "quiet_mode": "Quiet Mode",
                        "rapid_mode": "Fast Heating/Cooling",
                        "8heat_mode": "8 Heat Mode",
                        "eco_mode": "Eco",
                        "fan_speed_自动": "Auto speed",
                        "fan_speed_中风": "Medium",
                        "fan_speed_高风": "High",
                        "fan_speed_低风": "Low",
                        "t_zone1water_settemp1": "Zone 1 Set Temp",
                        "t_zone2water_settemp2": "Zone 2 Set Temp",
                        "STATE_CONTINUOUS": "Continuous",
                        "STATE_NORMAL": "Manual",
                        "STATE_AUTO": "Auto",
                        "STATE_DRY": "Clothes dry",
                        "STATE_OFF": "Off",
                        "STATE_ELECTRIC": "Electric heating",
                        "STATE_DUAL_MODE": "Dual Mode",
                        "STATE_DUAL_MODE_": "Boost",
                        "STATE_DUAL_1": "Fast",
                        "STATE_DUAL_1_": "Boost1",
                        "STATE_HEAT": "Heat",
                        "STATE_COOL": "Cool",
                        "STATE_HOT_WATER_COOL": "Cool & DHW",
                        "STATE_HOT_WATER_AUTO": "Auto & DHW",
                        "STATE_HOT_WATER": "only DHW",
                        "STATE_HOT_WATER_HEAT": "Heat & DHW",
                        "fan_speed_low": "Low",
                        "fan_speed_high": "High",
                        # DRYER_NUMBER_TYPES translations
                        "DelayEndTime_time_Hour": "End with",
                        "DelayEndTime_Hour": "Delay End Time (Hours)",
                        "DelayEndTime_Minute": "Delay End Time (Minutes)",
                        # DRYER_SENSOR_TYPES translations
                        "Selected_program_ID": "Program",
                        "energy": "Energy Consumption",
                        "machine_status": "Status",
                        "Appliance_status": "Status",
                        "Selected_program_remaining_time_in_minutes": "Remaining Time",
                        "error_code": "Error",
                        "Error_0": "ROM / EEPROM / FLASH / LCD",
                        "Error_1": "NTC",
                        "Error_2": "Communication PB/UI",
                        "Error_3": "Pump/Float switch",
                        "Error_4": "Overheating of heat pump",
                        "Error_5": "Maximum program time",
                        "Error_6": "Class B - relay failure",
                        "Error_7": "Class B - door failure",
                        "Error_8": "Class B - buttons failure",
                        "Error_9": "SW is not compatible",
                        "Error_10": "error",
                        "Error_11": "Communication motor/PB",
                        "Error_12": "Wifi- HEIDI number (pre-sent)",
                        "Error_13": "Wifi- HEIDI number(requested)",
                        "Error_14": "Frequency value 50/60Hz",
                        "Error_15": "Voltage check 0 > 260V or U < 180V",
                        "Error_16": "Voltage check 180V < U < 200V",
                        "Error_17": "Wifi module present - Connection of Wifi module and UI is checked.",
                        "Error_18": "Steam heater overheat - Temperature on NTC3 reached higher temperature as set Steam_Heater_LimitTemp.",
                        "washing_machine_running_status": "Running Status",
                        "washing_machine_water_consumption": "Total Water",
                        "washing_machine_energy_consumption": "Total Energy",
                        "washing_machine_remaining_time": "Remaining Time",
                        "washing_machine_spin_speed": "Spin Speed",
                        "asko_washing_machine_spin_speed_model": "Spin Speed",
                        "washing_machine_auto_dose": "Auto dose",
                        "asko_washing_machine_auto_dose": "Auto dose",
                        "washing_machine_machine_status": "Status",
                        "asko_washing_machine_machine_status": "Status",
                        "washing_machine_error_msg": "Error Message",
                        "washing_machine_detergent_dosage": "Detergent Dosage",
                        "washing_machine_softener_dosage": "Softener Dosage",
                        "asko_washing_machine_detergent_dosage": "Detergent",
                        "asko_washing_machine_softener_dosage": "Softener",
                        "washing_machine_program_name": "Program Name",
                        "WM_DelayEndTime_Hour": "Delay End Time (Hour)",
                        "WM_DelayEndTime_Minute": "Delay End Time (Minute)",
                        "power": "Power",
                        "pause": "Pause",
                        "run": "Start",
                        "start": "start",
                        "Error_1": "Open or short circuited connection on temperature sensor",
                        "Error_2": "Door lock connection is open",
                        "Error_3": "Water level is not reached",
                        "Error_4": "",
                        "Error_5": "",
                        "Error_6": "Heater defect / Target temperature cannot be reached",
                        "Error_7": "Water level does not reach empty level",
                        "Error_8": "Maximum spin speed is not reached",
                        "Error_9": "Water leakage detected",
                        "Error_10": "Water sensor signal is not recognized or it is out of range",
                        "Error_11": "Overflow",
                        "Error_12": "E12-ALL E12 errors",
                        "Error_13": "Unbalance failure",
                        "Error_14": "",
                        "Error_15": "Circular pump error",
                        "Error_16": "Error_16",
                        "Error_17": "Error_17",
                        "Error_18": "No communication UI and PMCU",
                        "Error_19": "Error_19",
                        "Error_20": "Error_20",
                        "Error_21": "Error_21",
                        "Error_22": "Door lock defect - door cannot be locked",
                        "Error_23": "Door lock defect - door cannot be unlocked",
                        "Error_24": "Error_24",
                        "Error_25": "Error_25",
                        "Error_26": "Door lock - Current limit reached",
                        "Error_27": "Error_27",
                        "Error_28": "Error_28",
                        "Error_29": "Error_29",
                        "Error_30": "Error_30",
                        "Error_31": "Error_31",
                        "Error_32": "Error_32",
                        "Error_33": "Error_33",
                        "Error_34": "Error_34",
                        "Error_35": "Error_35",
                        "Error_36": "No communication UI and PMCU",
                        "program_finished_title": "Program Finished",
                        "program_finished_message": "finished running",
                        "min": "min",
                        "h": "h",
                        "offline": "offline",
                        "Standby": "Standby",
                        "Running": "Running",
                        "Pause": "Pause",
                        "close": "close",
                        "open": "open",
                        "program_end": "program end",
                        "Error": "Alarm",
                        "less":"Less",
                        "middle":"Medium",
                        "more":"More",
                        "Cotton Dry": "Cotton Dry",
                        "Synthetics Dry": "Synthetics Dry",
                        "Wash&Dry": "Wash&Dry",
                        "Steam Refresh": "Steam Refresh",
                        "Allergy Care": "Allergy Care",
                        "Drum Clean": "Drum Clean",
                        "Cotton": "Cotton",
                        "Synthetics": "Synthetics",
                        "Eco 40-60": "Eco 40-60",
                        "Wool": "Wool",
                        "Quick 15": "Quick 15",
                        "Mix": "Mix",
                        "20℃": "20℃",
                        "Spin": "Spin",
                        "Allergy Steam": "Allergy Steam",
                        "Baby Steam Care": "Baby Steam Care",
                        "Dark Wash": "Dark Wash",
                        "Sportswear": "Sportswear",
                        "Down": "Down",
                        "Rinse+Spin": "Rinse+Spin",
                        "Silk": "Silk",
                        "60 Wash&Dry": "60 Wash&Dry",
                        "Cotton Color": "Cotton Color",
                        "Shirts": "Shirts",
                        "Standard A": "Standard A",
                        "Standard B": "Standard B",
                        "Soak": "Soak",
                        "Quick Wash": "Quick Wash",
                        "Heavy Wash": "Heavy Wash",
                        "Custom Program": "Custom Program",
                        "Delicate Wash": "Delicate Wash",
                        "Fragrance Retention": "Fragrance Retention",
                        "Indoor Dry": "Indoor Dry",
                        "Second Wash": "Second Wash",
                        "Blanket": "Blanket",
                        "Underwear": "Underwear",
                        "Uniform": "Uniform",
                        "Tub Clean 1": "Tub Clean 1",
                        "Tub Clean 2": "Tub Clean 2",
                        "Tub Clean 3": "Tub Clean 3",
                        "Power 49′": "Power 49′",
                        "Auto": "Auto",
                        "Super Clean": "Super Clean",
                        "Bedding": "Bedding",
                        "Jeans": "Jeans",
                        "Baby Care (Top Loader)": "Baby Care (Top Loader)",
                        "Towels": "Towels",
                        "Quiet Wash": "Quiet Wash",
                        "Daily Wash": "Daily Wash",
                        "SuperSoft": "SuperSoft",
                        "AI Smart Wash": "AI Smart Wash",
                        "Power Speed 39’": "Power Speed 39’",
                        "Color Wash": "Color Wash",
                        "Intensive Wash": "Intensive Wash",
                        "Hand Wash": "Hand Wash",
                        "Pet Laundry": "Pet Laundry",
                        "Full load 59": "Full load 59",
                        "95℃ Sterilize": "95℃ Sterilize",
                        "Normal": "Normal",
                        "Night Wash": "Night Wash",
                        "Manual Softener": "Manual Softener",
                        "Fragrance Boost": "Fragrance Boost",
                        "Premium Garments": "Premium Garments",
                        "Sterilize & Deodorize": "Sterilize & Deodorize",
                        "Soak (Front Loader)": "Soak (Front Loader)",
                        "Custom Program (Front Loader)": "Custom Program (Front Loader)",
                        "Quick Tub Clean": "Quick Tub Clean",
                        "3-Hour Tub Clean": "3-Hour Tub Clean",
                        "12-Hour Tub Clean": "12-Hour Tub Clean",
                        "Tub Dry": "Tub Dry",
                        "Second Wash (Front Loader)": "Second Wash (Front Loader)",
                        "Towel Soft Recovery": "Towel Soft Recovery",
                        "Room Drying": "Room Drying",
                        "Suit": "Suit",
                        "Heavy Duty": "Heavy Duty",
                        "Sanitize": "Sanitize",
                        "Whites": "Whites",
                        "Perm Press": "Perm Press",
                        "Power Rinse": "Power Rinse",
                        "Pre-Wash": "Pre-Wash",
                        "Mud Stain": "Mud Stain",
                        "Makeup Stain": "Makeup Stain",
                        "Food Stain": "Food Stain",
                        "Sweat Stain": "Sweat Stain",
                        "TimeDry": "TimeDry",
                        "Wash&Dry79/99": "Wash&Dry79/99",
                        "Plush_Toy": "Plush_Toy",
                        "stop": "Stop",
                        # Washing machine running phase status translations
                        "NOT_AVAILABLE": "Not Available",
                        "WEIGHING": "Weighing",
                        "PRE_WASHING": "Pre Washing",
                        "WASHING": "Washing",
                        "RINSING": "Rinsing",
                        "SOFTEN": "Softening",
                        "ANTI_CREASE": "Anti Crease",
                        "SPINNING": "Spinning",
                        "DRYING": "Drying",
                        "AIR": "Air Wash",
                        "PROGRAM_END": "Program End",
                        "DELAYING": "Delaying",
                        "AI": "AI Mode",
                        "UNBALANCE": "Unbalance",
                        "WIND_DRYING": "Wind Drying",
                        "PRE_SOAK": "Pre Soak",
                        "PUMP_CLEAN": "Pump Clean",
                        # Dryer running phase status translations
                        "COOL_DOWN": "Cool Down",
                        "PRE_HEAT": "Pre Heat",
                        "WRINKLE_CARE": "Wrinkle Care",
                        "starting_in": "Starting in",
                        "airing": "Airing",
                    }
                _LOGGER.debug("Loaded translations for %s:", lang)
            except Exception as e:
                _LOGGER.error(f"Failed to load translations for {lang}: {e}")
    def calculate_signature_sha256(self, secret, params):
        return base64.b64encode(hmac.new(bytes(secret, 'utf-8'), bytes(params, 'utf-8'), hashlib.sha256).digest()).decode('utf-8')

    def calculate_body_digest_sha256(self, body):
        if body and len(body) > 0:
            return base64.b64encode(hashlib.sha256(json.dumps(body).encode('utf-8')).digest()).decode('utf-8')
        return '47DEQpj8HBSa+/TImW+5JCeuQeRkm5NMpJWZG3hSuFU='

    def calculate_GMT_date(self):
        GMT_FORMAT = '%a, %d %b %Y %H:%M:%S GMT'
        # return 'Fri, 24 Jan 2025 06:50:51 GMT'
        return datetime.now(pytz.utc).strftime(GMT_FORMAT)

    def calculate_path(self, url):
        return re.sub(r'^https://[^/]*', '', url)

    def calaulate_encrypt(self, secret_key, method, path, gmt_date, header):
        return f'{secret_key}\n{method} {path}\ndate: {gmt_date}\n{header}\n'
        
    def _generate_uuid(self) -> str:
        """Generate a UUID string without dashes."""
        return f"{uuid.uuid1().hex}{int(time.time() * 1000)}"

    def _get_source_id(self) -> str:
        """Get or generate source ID."""
        if not self._source_id:
            uuid_str = self._generate_uuid()
            md5_uuid = hashlib.md5(uuid_str.encode()).hexdigest()
            self._source_id = f'td001002000{md5_uuid}'
        return self._source_id


    async def _api_request(
        self,
        method: str,
        endpoint: str,
        data: dict | None = None,
        headers: dict | None = None,
    ) -> dict:
        """Make an API request."""
        _LOGGER.debug("Making API request: %s %s", method, endpoint)
        try:
            # Ensure token is valid
            await self.oauth_session.async_ensure_token_valid()
            
            # Get system parameters
            params = await self._get_system_parameters()
            _LOGGER.debug("System parameters: %s", json.dumps(params, indent=2))
            
            # Merge with provided data if any
            request_data = data if data else {}
            _LOGGER.debug("Request data: %s", request_data)
            # Add system parameters at the root level
            request_data.update(params)
            
            # Log final request data
            _LOGGER.debug("Final request data: %s", json.dumps(request_data, indent=2))
            
            if headers is None:
                headers = {}
            # Add accessToken to headers only for GET requests
            if method.upper() == "GET":
                headers.update({
                    "accessToken": await self.oauth_session.async_get_access_token()
                })
            
            # Build full URL
            url = f"{API_BASE_URL}{endpoint}"
            
            # For GET requests, append parameters to URL
            if method.upper() == "GET":
                # Convert parameters to URL query string
                query_params = []
                # Create a copy of request_data and remove accessToken
                url_params = request_data.copy()
                url_params.pop("accessToken", None)
                
                for key, value in url_params.items():
                    if isinstance(value, (dict, list)):
                        value = json.dumps(value)
                    query_params.append(f"{key}={value}")
                query_string = "&".join(query_params)
                url = f"{url}?{query_string}"
                request_data = None  # Clear request body for GET
            

            app_id = CLIENT_ID
            app_secret = CLIENT_SECRET
            header_key = 'hi-params-encrypt'
            gmt_date = self.calculate_GMT_date()
            params = self.calaulate_encrypt(
                app_id,
                method,
                self.calculate_path(url),
                gmt_date,
                f'{header_key}: {app_id}'
            )
            _LOGGER.debug(f'params: \n{params}')

            sign = self.calculate_signature_sha256(
                app_secret,
                params,
            )
            _LOGGER.debug(f'sign: {sign}')
            # Prepare headers
            headers.update({
                f'{header_key}': f'{app_id}',
                'Date': gmt_date,
                'Authorization': f'Signature signature="{sign}", keyId="{app_id}",algorithm="hmac-sha256", headers="@request-target date {header_key}"',
                'Content-Type': 'application/json',
                'Digest': f'SHA-256={self.calculate_body_digest_sha256(request_data)}'
            })

            # Log request details
            _LOGGER.debug("Request details:")
            _LOGGER.debug("URL: %s", url)
            _LOGGER.debug("Method: %s", method)
            _LOGGER.debug("Headers: %s", {
                k: v if k.lower() != 'accessToken' else '***'
                for k, v in headers.items()
            })
            if request_data:
                _LOGGER.debug("Body: %s", json.dumps(request_data, indent=2))
            
            # Convert request_data to JSON string for POST requests
            data = json.dumps(request_data) if request_data else None
            
            async with self.session.request(
                method, 
                url, 
                data=data,
                headers=headers
            ) as resp:
                response_text = await resp.text()
                
                # Log response details
                _LOGGER.debug("Response details:")
                _LOGGER.debug("Status: %d", resp.status)
                _LOGGER.debug("Headers: %s", dict(resp.headers))
                _LOGGER.debug("Body: %s", response_text)
                
                # if resp.status == 401:
                #     _LOGGER.warning("Token expired, refreshing...")
                #     await self.oauth_session.async_ensure_token_valid()
                #     # Retry the request once
                #     return await self._api_request(method, endpoint, data, headers)
                    
                resp.raise_for_status()
                
                try:
                    response_data = json.loads(response_text)
                except json.JSONDecodeError as err:
                    _LOGGER.error("Failed to parse response as JSON: %s", err)
                    raise HisenseApiError(f"Invalid JSON response: {response_text}")
                    
                if not isinstance(response_data, dict):
                    raise HisenseApiError(f"Unexpected response format: {response_data}")
                    
                if response_data.get("resultCode") != 0:
                    error_msg = response_data.get("msg", "Unknown error")
                    raise HisenseApiError(f"API error: {error_msg}")
                # _LOGGER.debug("API response: %s", json.dumps(response_data, indent=2))    
                return response_data
                
        except aiohttp.ClientError as err:
            _LOGGER.error("HTTP request failed: %s", err)
            raise HisenseApiError(f"HTTP request failed: {err}")
        except Exception as err:
            _LOGGER.error("API request failed: %s", err)
            raise HisenseApiError(f"API request failed: {err}")

    async def _get_system_parameters(self) -> dict[str, Any]:
        """Generate system parameters."""
        # Get current timestamp
        timestamp = int(time.time() * 1000)
        
        # Generate random string
        uuid_str = str(uuid.uuid1()) + str(timestamp)
        random_str = hashlib.md5(uuid_str.encode()).hexdigest()
        
        # Get timezone
        timezone = str(self.hass.config.time_zone or "UTC")
#         //    val languageCodeList = arrayListOf(
# //            "1", "0", "27", "30",
# //            "37", "12", "38", "29",
# //            "32", "28", "26", "33",
# //            "14", "39", "19", "36",
# //            "18", "20", "21", "25",
# //            "35", "31", "10", "11",
# //            "5", "6", "8", "34",
# //            "7", "3", "9", "13",
# //            "2"
# //    )
# //    val languageTypeList = arrayListOf(
# //            en, zh_CN, zh_TW_HK, hi,
# //            ro, pl, bg, ms,
# //            id, sr_BA, hr, th,
# //            ko, hu, sv, kz,
# //            nb, fi, da, sl,
# //            sk, cs, nl, de,
# //            ru, fr, pt, uk,
# //            es, he, it, ja,
# //            ar
# //    )
# //    val languageNameList = arrayListOf(
# //            "English", "简体中文", "繁體中文 ", "हिंदी",
# //            "Română", "Polski", "български", "Bahasa Melayu",
# //            "Bahasa Indonesia", "Српски", "Hrvatski", "ภาษาไทย",
# //            "한국어", "Magyar", "Svenska", "Қазақ",
# //            "Norsk", "Suomi", "Dansk", "Slovenščina",
# //            "Slovenčina", "Čeština", "Nederlands", "Deutsch",
# //            "Pусский", "Français", "Português", "Українська",
# //            "Español", "עִברִית", "Italiano", "日本語", "العربية"
# //    )
        
        params = {
            "timeStamp": str(timestamp),
            "version": "8.1",
            "languageId": 1,
            "timezone": timezone,
            "randStr": random_str,
            "appId": CLIENT_ID,
            "sourceId": self._get_source_id(),
            "platformId": 5,  # Adding platformId as required by the API
        }
        
        # Add access token if available
        access_token = await self.oauth_session.async_get_access_token()
        if access_token:
            params["accessToken"] = access_token
            
        return params

    @property
    async def async_get_devices(self) -> dict[str, DeviceInfo]:
        """Get list of devices with their current status."""
        _LOGGER.debug("Fetching device list with status")
        try:
            # Get device list with status from /clife-svc/pu/get_device_status_list
            response = await self._api_request("GET", API_DEVICE_LIST)
            _LOGGER.info("device list response: %s", response)
            if not response:
                return {}
            
            devices = {}
            device_list = response.get("deviceList", [])
            
            for device_data in device_list:
                deviceTypeCode = device_data.get("deviceTypeCode")
                deviceFeatureCode = device_data.get("deviceFeatureCode")
                deviceFeatureName = device_data.get("deviceFeatureName")
                try:
                    if deviceTypeCode in ["027", "032"]:
                        try:
                            appliances = await self.async_get_appliances(device_data.get("puid"))
                            if appliances.get("success"):
                                device_data["brand"] = appliances.get("status").get("brand","")
                        except Exception as e:
                            _LOGGER.error(f"获取设备品牌信息失败: {e}")
                            # 出现异常时使用默认值
                            device_data["brand"] = ""
                    else:
                        brand_puid = await self.async_get_brand_puid(device_data.get("puid"))
                        if brand_puid.get("success"):
                            device_data["brand"] = brand_puid.get("status").get("brandCode","Hisense")
                    device = DeviceInfo(device_data)
                    supported_device_types = ["009", "008", "007", "006", "016", "035", "030", "032","027","025"]
                    if deviceTypeCode in supported_device_types:
                        devices[device.device_id] = device
                        self._devices[device.device_id] = device
                        _LOGGER.debug(
                            "Added supported device:\n%s",
                            device.debug_info()
                        )

                        response = await self.async_get_property_list(deviceTypeCode,deviceFeatureCode)
                        if "99" in deviceFeatureCode:
                            re = await self.async_query_static_data(device.puid)
                            _LOGGER.debug("Static data for re %s: %s", deviceFeatureCode,
                                          re)
                            self.static_data[device.device_id] = re.get("status")

                        # 海信牌洗衣机 程序列表
                        if deviceTypeCode == "025" or deviceTypeCode == "030":
                            functionListist = await self.async_get_hisnese_wm_functionlist(device.device_id,
                                                                                           device.puid,
                                                                                           device.wifi_id)
                            self.programs[device.device_id] = functionListist.get("status")
                        propertyList = response.get("status")
                        # power 


                        if deviceTypeCode == "027" or deviceTypeCode == "032":
                            functionListist = await self.async_get_asko_wm_functionlist(deviceTypeCode,deviceFeatureCode)
                            self.programs[device.device_id] = functionListist.get("status")
                            # re_27 = await self.async_query_static_data(device.puid)
                            if deviceTypeCode == "027":
                                sys_datas = await self.async_get_program_list_g(device)
                                self.g_td_programs[device.device_id] = sys_datas
                        propertyList = response.get("status")
                        # _LOGGER.debug("Static data for propertyList %s: %s", deviceFeatureCode,
                        #               propertyList)

                        # 使用 get_device_parser 获取 parser 类
                        parser_class = get_device_parser(deviceTypeCode, deviceFeatureCode)
                        _LOGGER.debug("Static data for parser class %s: %s: %s", deviceTypeCode, deviceFeatureCode,
                                      parser_class)

                        # 手动实例化 parser
                        parser = parser_class()
                        _LOGGER.debug("Static data for parser instance %s: %s: %s", deviceTypeCode, deviceFeatureCode, parser)

                        if isinstance(parser, BaseBeanParser):
                            filtered_parser = self.create_filtered_parser(parser, propertyList)
                            self.parsers[device.device_id] = filtered_parser
                        elif isinstance(parser, SplitWater035699Parser):
                            if isinstance(parser, SplitWater035699Parser):
                                # 判断有没有温区2
                                if device.status.get("f_zone2_select") == "0":
                                    # 创建一个新的 parser 对象
                                    new_parser = SplitWater035699Parser()

                                    # 复制除了 f_zone2water_temp2 和 t_zone2water_settemp2 之外的所有字段
                                    for key, value in parser.attributes.items():
                                        if key not in ["f_zone2water_temp2", "t_zone2water_settemp2"]:
                                            new_parser.attributes[key] = value
                                    parser = new_parser

                            self.parsers[device.device_id] = parser
                            _LOGGER.debug("三联供设备解析字段 %s:%s",
                                          device.device_id,
                                          self.parsers.get(device.device_id).attributes)
                        elif isinstance(parser, Humidity007Parser):
                            filtered_parser = self.create_humidity_parser(parser, propertyList)
                            self.parsers[device.device_id] = filtered_parser
                        elif isinstance(parser, Split006299Parser):
                            self.parsers[device.device_id] = parser
                        elif isinstance(parser, Humidity007499Parser):
                            self.parsers[device.device_id] = parser
                        elif isinstance(parser, Split008399Parser):
                            self.parsers[device.device_id] = parser
                        elif isinstance(parser, SplitAC009199Parser):
                            self.parsers[device.device_id] = parser
                        elif isinstance(parser, DishWasherParser):
                            self.parsers[device.device_id] = parser
                        elif isinstance(parser, Dryer030Parser):
                            # filtered_parser = self.create_dryer_parser(parser, propertyList)
                            self.parsers[device.device_id] = parser
                        elif isinstance(parser, Dryer032Parser):
                            # filtered_parser = self.create_dryer_parser(parser, propertyList)
                            self.parsers[device.device_id] = parser
                        elif isinstance(parser, WashingMachineAskoParser):
                            # filtered_parser = self.create_dryer_parser(parser, propertyList)
                            self.parsers[device.device_id] = parser
                        elif isinstance(parser, WashingMachineParser):
                            filtered_parser = self.create_washing_machine_parser(parser, propertyList)
                            self.parsers[device.device_id] = filtered_parser
                        else:
                            _LOGGER.error("Parser is not an instance of BaseBeanParser")
                            return


                        #判断是否有电量功能
                        has_power = False
                        property_keys = {prop.get('propertyKey') for prop in propertyList if 'propertyKey' in prop}
                        if deviceTypeCode == "009":#分体空调
                            if "99" not in deviceFeatureCode:
                                # _LOGGER.debug("009Ddevice feature code is :%s,and status = :%s", deviceFeatureCode,
                                #               property_keys)
                                target_keys = {'f_power_display', 'f_cool_qvalue', 'f_heat_qvalue'}
                                if target_keys & property_keys:
                                    has_power = True
                            else:
                                # _LOGGER.debug("009Ddevice feature code is :%s,and static_data = :%s",deviceFeatureCode,self.static_data[device.device_id])
                                if self.static_data[device.device_id].get("Power_function") == "1" or self.static_data.get("f_cool_or_heat_qvalue") == "1":
                                    has_power = True
                        elif deviceTypeCode in ['008','006','035']:#窗机 移动空调
                            if "99" not in deviceFeatureCode:
                                # _LOGGER.debug("008 006Ddevice feature code is :%s,and status = :%s", deviceFeatureCode,
                                #               property_keys)
                                if 'f_power_display' in property_keys:
                                    has_power = True
                            else:
                                # _LOGGER.debug("008 006Ddevice feature code is :%s,and static_data = :%s",deviceFeatureCode,self.static_data[device.device_id])
                                if self.static_data[device.device_id].get("Power_function") == "1":
                                    has_power = True

                        elif deviceTypeCode == "007":#除湿机
                            if "99" not in deviceFeatureCode:
                                # _LOGGER.debug("007Ddevice feature code is :%s,and status = :%s", deviceFeatureCode,
                                #               property_keys)
                                if 'f_power_display' in property_keys:
                                    has_power = True
                            else:
                                # _LOGGER.debug("007Ddevice feature code is :%s,and static_data = :%s",deviceFeatureCode,self.static_data[device.device_id])
                                if self.static_data[device.device_id].get("Power_function") == "1" :
                                    has_power = True
                        elif deviceTypeCode == "027" or deviceTypeCode == "032":#洗衣机 干衣机
                            not_show_total = [
                                    "WASHING-MACHINE",
                                    "WASHING-MACHINE-WM22",
                                    "WASHING-MACHINE-WM22-B2PLUS",
                                    "TUMBLE-DRYER",
                                    "TUMBLE-DRYER-SP22",
                                    "TUMBLE-DRYER-TD22-B2PLUS"
                                    ]
                            if deviceFeatureCode.upper() not in not_show_total:
                                    has_power = True
                        elif deviceTypeCode == "025" or deviceTypeCode == "030":#洗衣机 干衣机
                            has_power = True
                        else:
                            # _LOGGER.debug("Ddevice feature code is :%s,and status = :%s", deviceFeatureCode,
                            #               property_keys)
                            target_keys = {'f_power_display', 'f_cool_qvalue', 'f_heat_qvalue'}
                            if target_keys & property_keys:
                                has_power = True
                        _LOGGER.debug("Ddevice feature code is :%s,and has_power:%s:%s", deviceFeatureCode,
                                       has_power,device.name)
                        # else:
                        #     if "99" not in deviceFeatureCode:
                        #         _LOGGER.debug("Ddevice feature code is :%s,and status = :%s and has_power:%s", deviceFeatureCode,
                        #                       device.status,"f_power_display" in device.status)
                        #         if "f_power_display" in device.status:
                        #             has_power = True
                        #     else:
                        #         _LOGGER.debug("Ddevice feature code is :%s,and static_data = :%s",deviceFeatureCode,self.static_data)
                        #         if self.static_data.get("Power_function") == 1 or self.static_data.get("Power_detection") == 1:
                        #             has_power = True

                        if has_power and (deviceTypeCode not in ["027","032","025","030"]):
                            current_date = datetime.now().date().isoformat()
                            power_response = await self.async_get_hour_power(current_date, device.puid)
                            power = power_response.get("status")
                            current_time = datetime.now()
                            previous_hour = (current_time - timedelta(hours=1)).hour
                            previous_hour_str = str(previous_hour)
                            value = power.get(previous_hour_str)
                            _LOGGER.debug(
                                "Static data for power_response %s: %s ，当前时间：%s ，上个小时的时间：%s ，上个小时的电量：%s",
                                deviceFeatureCode,
                                power_response, current_time.hour, previous_hour_str, value)
                            _LOGGER.debug("Static data for device.status %s: %s", deviceFeatureCode,
                                          device.status)
                            device.status["f_power_consumption"] = value
                            _LOGGER.debug("Static data for f_power_consumption %s: %s", deviceFeatureCode,
                                          device.status)
                        elif has_power and (deviceTypeCode == "027" or deviceTypeCode == "032"):#洗衣机 干衣机
                            current_date = datetime.now().strftime("%Y-%m-%d")
                            power_response = await self.async_get_energy_consumption("day", current_date, current_date, current_date, device.puid)
                            
                            # 获取前一个小时的时间
                            current_time = datetime.now()
                            previous_hour = (current_time - timedelta(hours=1)).hour
                            previous_hour_str = f"{current_date} {previous_hour:02d}"
                            
                            # 从返回数据中获取前一个小时的电耗和水量
                            power_data = power_response.get("status", {})
                            
                            # 获取电耗
                            power_curve = power_data.get("power", {}).get("powerCurve", {})
                            previous_hour_power = power_curve.get(previous_hour_str, "0.00")
                            device.status["f_power_consumption"] = float(previous_hour_power)
                            
                            # 获取水量
                            if deviceTypeCode == "027":
                                water_curve = power_data.get("water", {}).get("waterCurve", {})
                                previous_hour_water = water_curve.get(previous_hour_str, "0.00")
                                device.status["f_water_consumption"] = float(previous_hour_water)
                            
                                _LOGGER.debug("device %s Previous hour : %s, Power: %s, Water: %s", deviceFeatureName, previous_hour_str, previous_hour_power, previous_hour_water)
                        elif has_power and (deviceTypeCode == "025" or deviceTypeCode == "030"):
                            # 能耗计算逻辑
                            device_key = f"energy_{device.device_id}"
                            dev_key = f"{device.device_id}"
                            
                            # 获取能耗值
                            value = device.status.get("Electricit_consumption_int", "0")
                            decimalValue = device.status.get("Electricit_consumption_decimal", "0")
                            decimalValue = "{:02d}".format(int(decimalValue))
                            current_consumption = float(f"{value}.{decimalValue}") if device.is_online else 0.0
                            
                            # 初始化存储
                            # energy_storage 已在 __init__ 方法中初始化
                            
                            # 获取当前累计值
                            if device_key not in self.energy_storage["cumulative_consumption"]:
                                self.energy_storage["cumulative_consumption"][device_key] = 0.0
                            
                            cumulative_consumption = self.energy_storage["cumulative_consumption"][device_key]
                            program_end_set = self.energy_storage["program_end"]
                            last_program_phase = self.energy_storage["last_program_phase"].get(device.device_id, "")
                            current_program_phase = device.status.get("Current_program_phase", "")
                            
                            # 检查程序状态变化
                            if last_program_phase in ["10", "5"] and current_program_phase not in ["10", "5"]:
                                # 程序重置，清除结束标志
                                if dev_key in program_end_set:
                                    _LOGGER.debug("Program reset detected, clearing program end flag for device %s", device.device_id)
                                    program_end_set.remove(dev_key)
                            
                            # 检查是否处于程序结束状态
                            is_program_end = False
                            if (deviceTypeCode == "025" and current_program_phase == "10") or \
                               (deviceTypeCode == "030" and current_program_phase == "5"):
                                is_program_end = True
                            
                            # 仅在程序结束且未记录过时记录能耗
                            if is_program_end and dev_key not in program_end_set:
                                _LOGGER.info("Program ended, recording consumption for device %s: %s", device.device_id, current_consumption)
                                
                                # 添加能耗到累计值
                                if device_key in self.energy_storage["last_consumption"]:
                                    last_consumption = self.energy_storage["last_consumption"][device_key]
                                    if current_consumption > last_consumption:
                                        # 正常增量，添加差值
                                        cumulative_consumption += (current_consumption - last_consumption)
                                        _LOGGER.debug("Added consumption difference: %s", current_consumption - last_consumption)
                                    else:
                                        # 设备计数器重置，添加完整值
                                        cumulative_consumption += current_consumption
                                        _LOGGER.debug("Device counter reset, added full consumption: %s", current_consumption)
                                else:
                                    # 首次读取，设置初始值
                                    cumulative_consumption = current_consumption
                                    _LOGGER.debug("First reading, set initial consumption: %s", current_consumption)
                                
                                # 更新存储值
                                self.energy_storage["cumulative_consumption"][device_key] = cumulative_consumption
                                self.energy_storage["last_consumption"][device_key] = current_consumption
                                program_end_set.add(dev_key)
                                self.energy_storage["last_program_phase"][device.device_id] = current_program_phase
                                
                                _LOGGER.debug("累计能耗计算: 当前值=%s, 累计值=%s", current_consumption, cumulative_consumption)
                            else:
                                # 更新上次程序阶段
                                self.energy_storage["last_program_phase"][device.device_id] = current_program_phase
                            
                            # 设置累计能耗值
                            device.status["f_power_consumption"] = cumulative_consumption
                            
                            # 水耗计算逻辑（仅 025 和 027 类型有水量）
                            if deviceTypeCode in ["025", "027"]:
                                water_key = f"water_{device.device_id}"
                                water_dev_key = f"water_{device.device_id}"
                                
                                # 获取水耗值
                                water_value = device.status.get("Water_consumption_int", "0")
                                water_decimal = device.status.get("Water_consumption_decimal", "0")
                                water_decimal = "{:02d}".format(int(water_decimal))
                                current_water = float(f"{water_value}.{water_decimal}") if device.is_online else 0.0
                                
                                # 获取当前累计水耗值
                                if water_key not in self.water_storage["cumulative_consumption"]:
                                    self.water_storage["cumulative_consumption"][water_key] = 0.0
                                
                                cumulative_water = self.water_storage["cumulative_consumption"][water_key]
                                water_program_end_set = self.water_storage["program_end"]
                                last_water_program_phase = self.water_storage["last_program_phase"].get(device.device_id, "")
                                current_water_program_phase = device.status.get("Current_program_phase", "")
                                
                                # 检查程序状态变化
                                if last_water_program_phase in ["10", "5"] and current_water_program_phase not in ["10", "5"]:
                                    # 程序重置，清除结束标志
                                    if water_dev_key in water_program_end_set:
                                        _LOGGER.debug("Water program reset detected, clearing program end flag for device %s", device.device_id)
                                        water_program_end_set.remove(water_dev_key)
                                
                                # 仅在程序结束且未记录过时记录水耗
                                if is_program_end and water_dev_key not in water_program_end_set:
                                    _LOGGER.info("Program ended, recording water consumption for device %s: %s", device.device_id, current_water)
                                    
                                    # 添加水耗到累计值
                                    if water_key in self.water_storage["last_consumption"]:
                                        last_water = self.water_storage["last_consumption"][water_key]
                                        if current_water > last_water:
                                            # 正常增量，添加差值
                                            cumulative_water += (current_water - last_water)
                                            _LOGGER.debug("Added water consumption difference: %s", current_water - last_water)
                                        else:
                                            # 设备计数器重置，添加完整值
                                            cumulative_water += current_water
                                            _LOGGER.debug("Device counter reset, added full water consumption: %s", current_water)
                                    else:
                                        # 首次读取，设置初始值
                                        cumulative_water = current_water
                                        _LOGGER.debug("First reading, set initial water consumption: %s", current_water)
                                    
                                    # 更新存储值
                                    self.water_storage["cumulative_consumption"][water_key] = cumulative_water
                                    self.water_storage["last_consumption"][water_key] = current_water
                                    water_program_end_set.add(water_dev_key)
                                    self.water_storage["last_program_phase"][device.device_id] = current_water_program_phase
                                    
                                    _LOGGER.debug("累计水耗计算: 当前值=%s, 累计值=%s", current_water, cumulative_water)
                                else:
                                    # 更新上次程序阶段
                                    self.water_storage["last_program_phase"][device.device_id] = current_water_program_phase
                                
                                # 设置累计水耗值
                                device.status["f_water_consumption"] = cumulative_water
                            
                            _LOGGER.debug("Static data for f_power_consumption %s: %s", deviceFeatureCode, device.status)
                        else:
                            self.parsers[device.device_id].remove_attribute("f_power_consumption")
                            self.parsers[device.device_id].remove_attribute("f_water_consumption")
                        _LOGGER.debug("Static data for device.status %s: %s", deviceFeatureCode,
                                      device.status)
                        # 填充故障列表
                        if deviceTypeCode not in ["027", "032", "025", "030"]:
                            data = await self.async_api_self_check("1", device.puid)
                            failed_data = data.get("status", {}).get("selfCheckFailedList")
                            _LOGGER.debug(
                                "Static data for self_check %s: 完整自检数据 %s: 单纯故障数据 %s",
                                deviceFeatureCode,
                                data, failed_data)
                            if failed_data:
                                failed_list = [item.get("statusKey") for item in failed_data]
                                # self.failed_data[device.device_id] = failed_list
                                device.failed_data = failed_list
                                _LOGGER.debug(
                                    "Static data for failed_list %s: 完整自检数据 %s: 单纯故障数据 %s: 取出所有的key %s",
                                    deviceFeatureCode,
                                    data, failed_data, failed_list)
                except Exception as device_err:
                    _LOGGER.error(
                        "Error processing device data: %s - %s",
                        device_data,
                        device_err
                    )
            _LOGGER.debug("self.parsers = %s", self.parsers)


            return devices
            
        except Exception as err:
            _LOGGER.error("Failed to fetch devices: %s", err)
            raise UpdateFailed(f"Error communicating with API: {err}")


    async def async_get_programs(self, device:DeviceInfo) -> dict[str, Any]:
        """Get list of device programs."""
        try:
            # Get device list with status from /clife-svc/pu/get_device_status_list
            response = await self._api_request("POST", API_PROGRAM_LIST, {"wifiId": device.wifi_id, "deviceId": device.device_id, "puid": device.puid})
            #_LOGGER.debug("Hisense programs type = %s, feature = %s, name = %s , response = %s", device.type_code, device.feature_code, device.name, response)

            functionList = response.get("functionList", [])
            if functionList:
                return functionList[0]
            else:
                return None
        except Exception as e:
            _LOGGER.error(e)
            return None


    async def async_get_static_property(self, device:DeviceInfo) -> None:
        """Get device static property."""
        #_LOGGER.debug("Get device static property: %s", device.to_dict())
        try:
            # Get device list with status from /clife-svc/pu/get_device_status_list
            response = await self._api_request("POST", API_STATIC_PROPERTY,
                                               {"wifiId": device.wifi_id, "deviceId": device.device_id,
                                                "puid": device.puid})
            _LOGGER.debug("Hisense static property name = %s, type = %s, feature = %s, response = %s", device.name, device.type_code,
                          device.feature_code, response)

            functionList = response.get("functionList", [])
            if functionList:
                return functionList[0]
            else:
                return None
        except Exception as e:
            _LOGGER.error(e)
            return None

    async def async_get_pu_property(self, device:DeviceInfo) -> None:
        """Get device static property."""
        #_LOGGER.debug("Get device pu property: %s", device.to_dict())
        try:
            # Get device list with status from /clife-svc/pu/get_device_status_list
            response = await self._api_request("POST", API_PU_PROPERTY,
                                               {"wifiId": device.wifi_id, "deviceId": device.device_id,
                                                "puid": device.puid})
            # _LOGGER.debug("Hisense pu property name = %s, type = %s, feature = %s, response = %s", device.name, device.type_code,
            #               device.feature_code, response)

            functionList = response.get("functionList", [])
            if functionList:
                return functionList[0]
            else:
                return None
        except Exception as e:
            _LOGGER.error(e)
            return None


    async def async_get_program_list_g (self, device:DeviceInfo) -> None:
        """Get device static property."""
        #_LOGGER.debug("Get device program list g: %s", device.to_dict())
        try:
            # Get device list with status from /clife-svc/pu/get_device_status_list
            response = await self._api_request("POST", API_PROGRAM_LIST_G,
                                               {"wifiId": device.wifi_id, "deviceId": device.device_id,
                                                "puid": device.puid})
            _LOGGER.info("Hisense program list g name = %s, type = %s, feature = %s, response = %s", device.name, device.type_code,
                          device.feature_code, response)

            functionList = response.get("data", [])
            if functionList:
                return functionList
            else:
                return None
        except Exception as e:
            _LOGGER.error(e)
            return None


    @staticmethod
    def create_humidity_parser(base_parser: Humidity007Parser, propertyList: list) -> Humidity007Parser:
        # 获取Humidity007Parser的attributes字典
        original_attributes = base_parser.attributes

        # 确保 original_attributes 是一个字典
        if not isinstance(original_attributes, dict):
            # _LOGGER.error("original_attributes is not a dictionary: %s", original_attributes)
            return Humidity007Parser()

        # 提取 propertyKey 形成一个新的列表
        property_keys = [prop.get('propertyKey') for prop in propertyList if
                         isinstance(prop, dict) and 'propertyKey' in prop]

        # 调试 property_keys 的内容
        # _LOGGER.debug("property_keys content: %s", property_keys)

        # 确保 property_keys 是一个可迭代的可哈希类型
        if not isinstance(property_keys, (list, set)):
            # _LOGGER.error("property_keys is not a list or set: %s", property_keys)
            return Humidity007Parser()

        # 确保 property_keys 中的元素是可哈希的类型
        if any(not isinstance(item, (str, int, float, tuple)) for item in property_keys):
            # _LOGGER.error("property_keys contains unhashable types: %s", property_keys)
            return Humidity007Parser()

        # 创建一个新的attributes字典，只包含交集中的DeviceAttribute
        filtered_attributes = {}
        for key in property_keys:
            if key in original_attributes:
                attribute = original_attributes[key]
                # 更新 value_range
                for prop in propertyList:
                    if prop.get('propertyKey') == key:
                        property_value_list = prop.get('propertyValueList')
                        if property_value_list:
                            attribute.value_range = property_value_list
                            break

                # 过滤 value_map
                if attribute.value_map:
                    # 将 property_value_list_keys 转换为集合
                    property_value_list_keys = ()
                    if property_value_list:
                        property_value_list_keys = set(property_value_list.split(','))

                    # 确保 value_map_keys 是一个集合
                    value_map_keys = set(attribute.value_map.keys())

                    # 使用 intersection 方法计算交集
                    filtered_value_map = {k: attribute.value_map[k] for k in
                                          value_map_keys.intersection(property_value_list_keys)}
                    attribute.value_map = filtered_value_map

                filtered_attributes[key] = attribute

        # 创建一个新的Humidity007Parser对象，并将filtered_attributes赋值给它的attributes属性
        new_parser = Humidity007Parser()
        new_parser._attributes = filtered_attributes
        return new_parser

    @staticmethod
    def create_washing_machine_parser(base_parser: WashingMachineParser, propertyList: list) -> WashingMachineParser:
        # 获取WashingMachineParser的attributes字典
        original_attributes = base_parser.attributes

        # 确保 original_attributes 是一个字典
        if not isinstance(original_attributes, dict):
            _LOGGER.error("original_attributes is not a dictionary: %s", original_attributes)
            return WashingMachineParser()

        # 提取 propertyKey 形成一个新的列表
        property_keys = [prop.get('propertyKey') for prop in propertyList if
                         isinstance(prop, dict) and 'propertyKey' in prop]

        # 调试 property_keys 的内容
        _LOGGER.debug("property_keys content: %s", property_keys)

        # 确保 property_keys 是一个可迭代的可哈希类型
        if not isinstance(property_keys, (list, set)):
            _LOGGER.error("property_keys is not a list or set: %s", property_keys)
            return WashingMachineParser()

        # 确保 property_keys 中的元素是可哈希的类型
        if any(not isinstance(item, (str, int, float, tuple)) for item in property_keys):
            _LOGGER.error("property_keys contains unhashable types: %s", property_keys)
            return WashingMachineParser()

        # 创建一个新的attributes字典，只包含交集中的DeviceAttribute
        filtered_attributes = {}
        for key in property_keys:
            if key in original_attributes:
                attribute = original_attributes[key]
                # 更新 value_range
                for prop in propertyList:
                    if prop.get('propertyKey') == key:
                        property_value_list = prop.get('propertyValueList')
                        if property_value_list:
                            attribute.value_range = property_value_list
                            break

                # 过滤 value_map
                if attribute.value_map:
                    # 将 property_value_list_keys 转换为集合
                    property_value_list_keys = ()
                    if property_value_list:
                        property_value_list_keys = set(property_value_list.split(','))

                    # 确保 value_map_keys 是一个集合
                    value_map_keys = set(attribute.value_map.keys())

                    # 使用 intersection 方法计算交集
                    filtered_value_map = {k: attribute.value_map[k] for k in
                                          value_map_keys.intersection(property_value_list_keys)}
                    attribute.value_map = filtered_value_map

                filtered_attributes[key] = attribute

        # 创建一个新的WashingMachineParser对象，并将filtered_attributes赋值给它的attributes属性
        new_parser = WashingMachineParser()
        new_parser._attributes = filtered_attributes
        return new_parser

    @staticmethod
    def create_filtered_parser(base_parser: BaseDeviceParser, propertyList: list) -> BaseBeanParser:
        # 获取BaseBeanParser的attributes字典
        original_attributes = base_parser.attributes

        # 确保 original_attributes 是一个字典
        if not isinstance(original_attributes, dict):
            _LOGGER.error("original_attributes is not a dictionary: %s", original_attributes)
            return BaseBeanParser()

        # 提取 propertyKey 形成一个新的列表
        property_keys = [prop.get('propertyKey') for prop in propertyList if
                         isinstance(prop, dict) and 'propertyKey' in prop]

        # 调试 property_keys 的内容
        _LOGGER.debug("property_keys content: %s", property_keys)

        # 确保 property_keys 是一个可迭代的可哈希类型
        if not isinstance(property_keys, (list, set)):
            _LOGGER.error("property_keys is not a list or set: %s", property_keys)
            return BaseBeanParser()

        # 确保 property_keys 中的元素是可哈希的类型
        if any(not isinstance(item, (str, int, float, tuple)) for item in property_keys):
            _LOGGER.error("property_keys contains unhashable types: %s", property_keys)
            return BaseBeanParser()

        # 创建一个新的attributes字典，只包含交集中的DeviceAttribute
        filtered_attributes = {}
        for key in property_keys:
            if key in original_attributes:
                attribute = original_attributes[key]
                # 更新 value_range
                for prop in propertyList:
                    if prop.get('propertyKey') == key:
                        property_value_list = prop.get('propertyValueList')
                        if property_value_list:
                            attribute.value_range = property_value_list
                            break

                # 过滤 value_map
                if attribute.value_map:
                    # 将 property_value_list_keys 转换为集合
                    property_value_list_keys = ()
                    if property_value_list:
                        property_value_list_keys = set(property_value_list.split(','))

                    # 确保 value_map_keys 是一个集合
                    value_map_keys = set(attribute.value_map.keys())

                    # 使用 intersection 方法计算交集
                    filtered_value_map = {k: attribute.value_map[k] for k in
                                          value_map_keys.intersection(property_value_list_keys)}
                    attribute.value_map = filtered_value_map

                filtered_attributes[key] = attribute
                # 新增：强制添加electric字段
                if "f_power_consumption" not in filtered_attributes:
                    # 创建DeviceAttribute实例
                    filtered_attributes["f_power_consumption"] = DeviceAttribute(
                        key="f_power_consumption",
                        name="电量累积消耗值",
                        attr_type="Number",
                        step=1,
                        read_write="R",
                    )
                    _LOGGER.debug("强制添加了f_power_consumption字段到解析器:%s")

        #_LOGGER.debug("filtered_attributes content: %s", filtered_attributes)
        # 创建一个新的BaseBeanParser对象，并将filtered_attributes赋值给它的attributes属性
        new_parser = BaseBeanParser()
        new_parser._attributes = filtered_attributes

        return new_parser

    @staticmethod
    def create_dryer_parser(base_parser: BaseDeviceParser, propertyList: list) -> BaseBeanParser:
        # 获取BaseBeanParser的attributes字典
        original_attributes = base_parser.attributes

        # 确保 original_attributes 是一个字典
        if not isinstance(original_attributes, dict):
            _LOGGER.error("original_attributes is not a dictionary: %s", original_attributes)
            return BaseBeanParser()

        # 提取 propertyKey 形成一个新的列表
        property_keys = [prop.get('propertyKey') for prop in propertyList if
                         isinstance(prop, dict) and 'propertyKey' in prop]

        # 调试 property_keys 的内容
        _LOGGER.debug("property_keys content: %s", property_keys)

        # 确保 property_keys 是一个可迭代的可哈希类型
        if not isinstance(property_keys, (list, set)):
            _LOGGER.error("property_keys is not a list or set: %s", property_keys)
            return BaseBeanParser()

        # 确保 property_keys 中的元素是可哈希的类型
        if any(not isinstance(item, (str, int, float, tuple)) for item in property_keys):
            _LOGGER.error("property_keys contains unhashable types: %s", property_keys)
            return BaseBeanParser()

        # 创建一个新的attributes字典，只包含交集中的DeviceAttribute
        filtered_attributes = {}
        for key in property_keys:
            if key in original_attributes:
                attribute = original_attributes[key]
                # 更新 value_range
                property_values = []
                for prop in propertyList:
                    if prop.get('propertyKey') == key:
                        property_value_list = prop.get('propertyValueList')
                        if property_value_list:
                            if "," in property_value_list:
                                property_values = property_value_list.split(',')
                            elif ";" in property_value_list:
                                property_values = property_value_list.split(";")
                            
                            value_range = []
                            for p in property_values:
                                l = p.split(":")
                                if len(l) > 1:
                                    value_range.append(l[0])
                            attribute.value_range = ",".join(value_range)
                            break

                # 过滤 value_map
                if attribute.value_map:
                    # 将 property_value_list_keys 转换为集合
                    property_value_list_keys = set(property_values)

                    # 确保 value_map_keys 是一个集合
                    value_map_keys = set(attribute.value_map.keys())

                    # 使用 intersection 方法计算交集
                    # filtered_value_map = {k: attribute.value_map[k] for k in
                    #                       value_map_keys.intersection(property_value_list_keys)}
                    filtered_value_map = {}
                    for p in property_value_list_keys:
                        l = p.split(":")
                        if len(l) > 1:
                            filtered_value_map[l[0]] = l[1]
                    attribute.value_map = filtered_value_map

                filtered_attributes[key] = attribute
                # 新增：强制添加electric字段
                if "electric" not in filtered_attributes:
                    # 创建DeviceAttribute实例
                    filtered_attributes["electric"] = DeviceAttribute(
                        key="electric",
                        name="电量累积消耗值",
                        attr_type="Number",
                        step=1,
                        read_write="R",
                    )
                    _LOGGER.debug("强制添加了electric字段到解析器:%s")

        # 创建一个新的BaseBeanParser对象，并将filtered_attributes赋值给它的attributes属性
        new_parser = BaseBeanParser()
        new_parser._attributes = filtered_attributes

        return new_parser

    async def async_setup_websocket(self) -> None:
        """Set up WebSocket connection."""
        if self._websocket is None:
            self._websocket = HisenseWebSocket(
                self.hass,
                self.oauth_session,
                self._handle_status_update,
            )
            await self._websocket.async_connect()

    async def async_cleanup(self) -> None:
        """Clean up resources."""
        if self._websocket is not None:
            await self._websocket.async_disconnect()
            self._websocket = None

    def register_status_callback(
        self,
        device_id: str,
        callback: Callable[[dict[str, Any]], None],
    ) -> None:
        """Register a callback for device status updates."""
        self._status_callbacks[device_id] = callback

    def _handle_status_update(self, device_id: str, properties: dict[str, Any]) -> None:
        """Handle status update from WebSocket."""
        if callback := self._status_callbacks.get(device_id):
            callback(properties)

    def _parse_device_status(self, device: DeviceInfo) -> dict[str, Any]:
        """Parse device status based on device type."""
        # _LOGGER.debug(
        #     "Parsing status for device %s (type: %s-%s)",
        #     device.name, device.type_code, device.feature_code
        # )
        try:
            parser = self.parsers.get(device.device_id)
            parsed_status = parser.parse_status(device.status)
            # _LOGGER.info(
            #     "Device %s (%s-%s) status: %s",
            #     device.name,
            #     device.type_code,
            #     device.feature_code,
            #     parsed_status
            # )
            return parsed_status
        except ValueError as err:
            _LOGGER.error(
                "Failed to parse status for device %s (%s-%s): %s",
                device.name,
                device.type_code,
                device.feature_code,
                err
            )
            return {}

    async def get_device_status(self, device_id: str) -> dict[str, Any]:
        """Get device status from cached device list."""
        device = self._devices.get(device_id)
        if not device:
            _LOGGER.info("Device %s not found in cache, refreshing...", device_id)
            # If device not in cache, refresh the device list once
            devices = await self.async_get_devices
            device = devices.get(device_id)
            if not device:
                raise HisenseApiError(f"Device not found: {device_id}")
        
        return self._parse_device_status(device)

    async def async_control_device(
        self,
        puid: str,
        properties: dict[str, Any],
    ) -> dict[str, Any]:
        # _LOGGER.debug("测试设备反应时间，下发指令 %s", property)
        """Control device by setting properties.
        
        Args:
            puid: Device ID to control
            properties: Properties to set, e.g. {"power": True, "mode": "cool"}
            
        Returns:
            Dict containing the response status and any returned properties
            
        Raises:
            HisenseApiError: If the API request fails
        """
        try:
            params = {
                "puid": puid,
                "properties": properties,
            }
            
            response = await self._api_request(
                "POST",
                API_DEVICE_CONTROL,
                data=params,
            )
            if response.get("resultCode") == 0:
                return {
                    "success": True,
                    "status": response.get("kvMap", {}),
                }
            else:
                error_msg = response.get("msg", "Unknown error")
                raise HisenseApiError(f"Control failed: {error_msg}")
                
        except Exception as err:
            raise HisenseApiError(f"Failed to control device: {err}") from err

    async def async_control_device_cmd(
        self,
        puid: str,
        properties: dict[str, Any],
        phone_code: str,
    ) -> dict[str, Any]:
        # _LOGGER.debug("测试设备反应时间，下发指令 %s", property)
        """Control device by setting properties.
        
        Args:
            puid: Device ID to control
            properties: Properties to set, e.g. {"power": True, "mode": "cool"}
            
        Returns:
            Dict containing the response status and any returned properties
            
        Raises:
            HisenseApiError: If the API request fails
        """
        try:
            params = {
                "puid": puid,
                "properties": properties,
                "phoneCode": phone_code,
            }
            
            response = await self._api_request(
                "POST",
                API_DEVICE_CONTROL,
                data=params,
            )
            if response.get("resultCode") == 0:
                return {
                    "success": True,
                    "status": response.get("kvMap", {}),
                }
            else:
                error_msg = response.get("msg", "Unknown error")
                raise HisenseApiError(f"Control failed: {error_msg}")
                
        except Exception as err:
            raise HisenseApiError(f"Failed to control device: {err}") from err

    async def async_query_static_data(
            self,
            puid: str
    ) -> dict[str, Any]:
        try:
            params = {
                "puid": puid
            }

            response = await self._api_request(
                "POST",
                API_QUERY_STATIC_DATA,
                data=params,
            )
            # if puid == 'pu000270000000000007428680001202300032760016':
            #     _LOGGER.debug("async_query_static_data_027 : %s", response)
            #_LOGGER.debug("async_query_static_data : %s", response)
            if response.get("resultCode") == 0:
                return {
                    "success": True,
                    "status": response.get("data"),
                }
            else:
                error_msg = response.get("msg", "Unknown error")
                raise HisenseApiError(f"Control failed: {error_msg}")

        except Exception as err:
            raise HisenseApiError(f"Failed to control device: {err}") from err

    async def async_get_property_list(
            self,
            deviceTypeCode: str,
            deviceFeatureCode: str,
    ) -> dict[str, Any]:
        try:
            params = {
                "deviceTypeCode": deviceTypeCode,
                "deviceFeatureCode": deviceFeatureCode,
            }

            response = await self._api_request(
                "GET",
                API_GET_PROPERTY_LTST,
                data=params,
            )
            _LOGGER.debug("async_get_property_list : %s", response)
            if response.get("resultCode") == 0:
                return {
                    "success": True,
                    "status": response.get("properties", {}),
                }
            else:
                error_msg = response.get("msg", "Unknown error")
                raise HisenseApiError(f"Control failed: {error_msg}")

        except Exception as err:
            raise HisenseApiError(f"Failed to control device: {err}") from err

    async def async_get_hour_power(
            self,
            date: str,
            puid: str,
    ) -> dict[str, Any]:
        try:
            params = {
                "date": date,
                "puid": puid,
            }

            response = await self._api_request(
                "POST",
                API_GET_HOUR_POWER,
                data=params,
            )
            _LOGGER.info("%s async_get_hour_power  %s", puid, response)
            if response.get("resultCode") == 0:
                return {
                    "success": True,
                    "status": response.get("powerConsumption", {}),
                }
            else:
                error_msg = response.get("msg", "Unknown error")
                raise HisenseApiError(f"Control failed: {error_msg}")

        except Exception as err:
            raise HisenseApiError(f"Failed to control device: {err}") from err

    async def async_api_self_check(
            self,
            noRecord: str,
            puid: str,
    ) -> dict[str, Any]:
        try:
            params = {
                "noRecord": noRecord,
                "puid": puid,
            }

            response = await self._api_request(
                "POST",
                API_SELF_CHECK,
                data=params,
            )
            # _LOGGER.debug("async_api_self_check: %s", response)
            if response.get("resultCode") == 0:
                return {
                    "success": True,
                    "status": response.get("data", {}),
                }
            else:
                error_msg = response.get("msg", "Unknown error")
                raise HisenseApiError(f"Control failed: {error_msg}")

        except Exception as err:
            raise HisenseApiError(f"Failed to control device: {err}") from err


    async def async_get_hisnese_wm_functionlist(
            self,
            deviceId: str,
            puid: str,
            wifiId: str,
    ) -> dict[str, Any]:
        try:
            params = {
                "deviceId": deviceId,
                "puid": puid,
                "wifiId": wifiId,
            }
            response = await self._api_request(
                "POST",
                API_PROGRAM_LIST,
                data=params,
            )
            _LOGGER.debug("async_get_hisnese_wm_functionlist  %s", response)
            if response.get("resultCode") == 0:
                return {
                    "success": True,
                    "status": response.get("functionList", {}),
                }
            else:
                error_msg = response.get("msg", "Unknown error")
                #raise HisenseApiError(f"Control failed: {error_msg}")
                return {
                    "success": False,
                    "status": {},
                }

        except Exception as err:
            raise HisenseApiError(f"Failed to get device function list: {err}") from err

    async def async_get_asko_wm_functionlist(
                self,
                deviceTypeCode: str,
                deviceFeatureCode: str,
        ) -> dict[str, Any]:
            try:
                params = {
                    "deviceTypeCode": deviceTypeCode,
                    "featureCode": deviceFeatureCode,
                }
                response = await self._api_request(
                    "GET",
                    API_PROGRAM_LIST_NAME_G,
                    data=params,
                )
                if deviceFeatureCode == "washing-machine-wm86-style":
                    _LOGGER.info("%s async_get_asko_wm_functionlist  %s", deviceFeatureCode, response)
                if response.get("resultCode") == 0:
                    return {
                        "success": True,
                        "status": response.get("functionList", {}),
                    }
                else:
                    error_msg = response.get("msg", "Unknown error")
                    #raise HisenseApiError(f"Control failed: {error_msg}")
                    return {
                        "success": False,
                        "status": {},
                    }

            except Exception as err:
                raise HisenseApiError(f"Failed to get device function list: {err}") from err

    async def async_get_energy_consumption(
            self,
            searchType: str,
            dataStart: str,
            dateEnd: str,
            dateCurr: str,
            puid: str,
    ) -> dict[str, Any]:
        try:
            params = {
                "dateCurr": dateCurr,
                "dateEnd": dateEnd,
                "dataStart": dataStart,
                "searchType": searchType,
                "puids": [puid],
            }

            response = await self._api_request(
                "POST",
                API_GET_ENERGY_CONSUMPTION,
                data=params,
            )
            _LOGGER.debug("%s async_get_energy_consumption  %s", puid, response)
            if response.get("resultCode") == 0:
                return {
                    "success": True,
                    "status": response.get("data", {}),
                }
            else:
                error_msg = response.get("msg", "Unknown error")
                raise HisenseApiError(f"Control failed: {error_msg}")

        except Exception as err:
            raise HisenseApiError(f"Failed to control device: {err}") from err

    async def async_get_brand_puid(
            self,
            puid: str,
    ) -> dict[str, Any]:
        try:
            params = {
                "puid": puid,
            }

            response = await self._api_request(
                "POST",
                API_GET_BRAND_PUID,
                data=params,
            )
            _LOGGER.debug("%s async_get_brand_puid  %s", puid, response)
            if response.get("resultCode") == 0:
                return {
                    "success": True,
                    "status": response.get("data", {}),
                }
            else:
                error_msg = response.get("msg", "Unknown error")
                raise HisenseApiError(f"Control failed: {error_msg}")

        except Exception as err:
            raise HisenseApiError(f"Failed to control device: {err}") from err

    async def async_get_appliances(
            self,
            puid: str,
    ) -> dict[str, Any]:
        try:
            params = {
                "customerId": "123",
                "platformId": 5,
                "puidList": [{"puid": puid}],
            }
            _LOGGER.debug("%s async_get_appliances  %s", puid, params)
            response = await self._api_request(
                "POST",
                API_GET_APPLIANCES,
                data=params,
            )
            _LOGGER.debug("%s async_get_appliances  %s", puid, response)
            if response.get("resultCode") == 0:
                return {
                    "success": True,
                    "status": response.get("applianceProfileList", [{}])[0],
                }
            else:
                error_msg = response.get("msg", "Unknown error")
                raise HisenseApiError(f"Control failed: {error_msg}")

        except Exception as err:
            raise HisenseApiError(f"Failed to control device: {err}") from err
