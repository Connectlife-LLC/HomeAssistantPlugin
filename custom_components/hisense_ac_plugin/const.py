"""Constants for the Hisense AC Plugin integration."""
from typing import Final, Dict, Any, NamedTuple
from dataclasses import dataclass
from homeassistant.components.climate import ClimateEntityFeature, HVACMode
from homeassistant.components.climate.const import (
    ATTR_HVAC_MODE,
    DEFAULT_MAX_TEMP,
    DEFAULT_MIN_TEMP,
    SWING_OFF,
    SWING_VERTICAL,
    SWING_HORIZONTAL,
    SWING_BOTH,
)
from homeassistant.const import ATTR_TEMPERATURE, Platform

DOMAIN = "hisense_ac_plugin"
DOMAINW = "hisense_we_plugin"
STATE_HIGH_DEMANDONE = "high_demand_one"
# Custom Attributes
ATTR_INDOOR_TEMPERATURE = "indoor_temperature"
ATTR_INDOOR_HUMIDITY = "indoor_humidity"
ATTR_ENERGY_CONSUMPTION = "energy_consumption"
ATTR_QUIET_MODE = "quiet_mode"
ATTR_RAPID_MODE = "rapid_mode"
ATTR_8_DEGREE_HEAT = "eight_degree_heat"
ATTR_WATER_TANK_TEMP = "water_tank_temperature"
ATTR_ZONE_TEMPERATURE = "zone_temperature"
ATTR_AC_TYPE = "ac_type"

# # 测试环境
# OAUTH2_AUTHORIZE = "https://test-oauth.hijuconn.com/login"
# OAUTH2_TOKEN = "https://test-oauth.hijuconn.com/oauth/token"
# WEBSOCKET_URL = "wss://test-clife-eu-gateway.hijuconn.com/msg/get_msg_and_channels"
# # API_BASE_URL = "https://test-juapi-3rd.hijuconn.com"
# API_BASE_URL = "https://api-gw-test.connectlife.io"

# 正式环境
OAUTH2_AUTHORIZE = "https://oauth.hijuconn.com/login"
OAUTH2_TOKEN = "https://oauth.hijuconn.com/oauth/token"
WEBSOCKET_URL = "wss://clife-eu-gateway.hijuconn.com/msg/get_msg_and_channels"
API_BASE_URL = "https://api-gw.connectlife.io"

# OAuth2 Configuration
# OAUTH2_AUTHORIZE = "https://test-oauth.hijuconn.com/login"
# OAUTH2_TOKEN = "https://test-oauth.hijuconn.com/oauth/token"

# WebSocket
# WEBSOCKET_URL = "wss://clife-eu-gateway.hijuconn.com/msg/get_msg_and_channels"
# WEBSOCKET_URL = "wss://test-clife-eu-gateway.hijuconn.com/msg/get_msg_and_channels"
WEBSOCKET_RECONNECT_INTERVAL = 30  # seconds

# API Configuration
# API_BASE_URL = "https://test-clife-eu-gateway.hijuconn.com"
# API_BASE_URL = "https://test-juapi.hijuconn.com"
# API_BASE_URL = "https://test-juapi-3rd.hijuconn.com"

API_DEVICE_LIST = "/clife-svc/pu/get_device_status_list"
API_GET_PROPERTY_LTST = "/clife-svc/get_property_list"#获取设备属性列表
API_QUERY_STATIC_DATA = "/clife-svc/pu/query_static_data"#使用puId获取设备属性列表
API_DEVICE_CONTROL = "/device/pu/property/set"
API_SELF_CHECK = "/basic/self_check/info"#获取故障信息
API_GET_HOUR_POWER = "/clife-svc/pu/get_hour_power"#获取电量信息
API_PROGRAM_LIST = "/washservice/pu/dryerWash/getDeviceFunctionList"
API_PROGRAM_LIST_NAME_G = "/dms/getDeviceFunctionList"
API_STATIC_PROPERTY = "/clife-svc/pu/query_static_data"
API_PU_PROPERTY = "/device/pu/property/get"
API_PROGRAM_LIST_G = "/clife-svc/pu/query_system_data"

API_GET_ENERGY_CONSUMPTION = "/clife-svc/pu/getEnergyConsumption"

API_GET_BRAND_PUID = "/device-adapter/brand/puid"

API_GET_APPLIANCES = "/dms/pu/query_appliance_profile_batch"
# Client credentials
CLIENT_ID = "9793620883275788"
CLIENT_SECRET = "7h1m3gZVlILyBvIFBNmzXwoFYLhkGqG9NQd2jBzuZCqJKCTyCtYwQtXi4tVBjg9B"

# Token settings
TOKEN_EXPIRY_MARGIN = 60  # seconds before token expiry to refresh

# Update interval
UPDATE_INTERVAL = 6000  # seconds

# Temperature settings
MIN_TEMP = 16
MAX_TEMP = 30
MIN_TEMP_WATER = 16
MAX_TEMP_WATER = 30
# Device Types
class DeviceType(NamedTuple):
    """Device type definition."""
    type_code: str
    feature_code: str
    description: str

# Known device types
DEVICE_TYPES = {
    # Split AC
    ("009", "199"): DeviceType("009", "199", "Split Air Conditioner"),
    # Window AC
    ("008", "399"): DeviceType("008", "399", "Window Air Conditioner"),
    # Add more device types here as needed
    ("025", "1wj105008v0w"): DeviceType("025", "1wj105008v0w", "Washing Machine"),
}

# Status Keys
class StatusKey:
    """Status keys for device properties."""
    POWER = "t_power"
    MODE = "t_work_mode"  # Changed from t_mode to t_work_mode
    FAN_SPEED = "t_fan_speed"
    TEMPERATURE = "f_temp_in"  # 只读温度
    T_TEMP_TYPE = "t_temp_type"  # 只读温度
    FHUMIDITY = "f_humidity"  # 只读湿度
    WATER_TANK_TEMP = "f_water_tank_temp"  # 水箱温度
    DHW_TEMP = "t_dhw_temp"  # 水箱温度
    ZONE1WATER_TEMP1 = "f_zone1water_temp1"  # 水箱温度
    ZONE1WATER_SETTEMP1 = "t_zone1water_settemp1"  # 水箱温度
    ZONE2WATER_TEMP2 = "f_zone2water_temp2"  # 水箱温度
    CONSUMPTION = "f_power_consumption"  # 耗电量
    IN_WATER_TEMP = "f_in_water_temp"  # 进水口温度
    OUT_WATER_TEMP = "f_out_water_temp"  # 出水口温度
    ELECTRIC_HEATING = "f_electric_heating"  # 电加热状态
    TARGET_TEMP = "t_temp"  # Target temperature
    HUMIDITY = "t_humidity"
    SWING = "t_up_down"  # Changed to match actual API response
    QUIET = "t_fan_mute"  # Changed to match actual API response
    RAPID = "t_super"  # Changed to match actual API response
    EIGHTHEAT = "t_8heat"  # 8°加热
    ECO = "t_eco"  # 8°加热
    EIGHT_HEAT = "t_8_heat"
    ENERGY = "f_electricity"  # Changed to match actual API response
    WATER_TEMP = "t_water_temp"
    ZONE_TEMP = "t_zone_temp"
    F_E_INTEMP = "f_e_intemp"
    # Washing Machine specific status keys
    WASHING_RUNNING_STATUS = "Actions"
    WASHING_REMAINING_TIME = "Selected_program_remaining_time_in_minutes"
    WASHING_TOTAL_TIME = "t_total_time"
    WASHING_DOOR_STATUS = "t_door_status"
    WASHING_WATER_LEVEL = "t_water_level"
    WASHING_SPIN_SPEED = "Spin_speed_rpm"
    WASHING_SPIN_SPEED_MODEL = "Selected_program_washing_spin_speed_rpm_status"
    WASHING_WATER_TEMPERATURE = "t_temperature"
    WASHING_PROGRAM_STAGE = "t_program_stage"
    WASHING_CURRENT_POWER = "t_current_power"
    WASHING_WATER_CONSUMPTION = "Water_consumption_int"
    WASHING_ENERGY_CONSUMPTION = "Electricit_consumption_int"
    WASHING_AUTO_DOSE = "AutoDose"
    ASKO_WASHING_AUTO_DOSE = "Auto_dose_system_setting_status"
    WASHING_MACHINE_STATUS = "machine_status"
    ASKO_WASHING_MACHINE_STATUS = "Status"
    WASHING_ERROR_MSG = "error_code"
    WASHING_ENERGY_LABEL = "f_energy_label"
    WASHING_DETERGENT_DOSAGE = "Detergent"
    WASHING_SOFTENER_DOSAGE = "Softener"
    
    ASKO_WASHING_DETERGENT_DOSAGE = "ADS_Settings_Current_Program_Detergent_setting_status"
    ASKO_WASHING_SOFTENER_DOSAGE = "ADS_Settings_Current_Program_Softener_setting_status"

    WASHING_DIRT_LEVEL = "t_dirt_level"
    WASHING_PROGRAM_NAME = "Selected_program_ID"
    ASKO_WASHING_PROGRAM_NAME = "Selected_program_id_status"
    WASHING_STEAM_LEVEL = "t_steam_level"
    WASHING_STAIN_TYPE = "t_stain_type"
    F_E_INCOILTEMP = "f_e_incoiltemp"
    F_E_INHUMIDITY = "f_e_inhumidity"
    F_E_INFANMOTOR = "f_e_infanmotor"
    F_E_ARKGRILLE = "f_e_arkgrille"
    F_E_INVZERO = "f_e_invzero"
    F_E_INCOM = "f_e_incom"
    F_E_INDISPLAY = "f_e_indisplay"
    F_E_INKEYS = "f_e_inkeys"
    F_E_INWIFI = "f_e_inwifi"
    F_E_INELE = "f_e_inele"
    F_E_INEEPROM = "f_e_ineeprom"
    F_E_OUTEEPROM = "f_e_outeeprom"
    F_E_OUTCOILTEMP = "f_e_outcoiltemp"
    F_E_OUTGASTEMP = "f_e_outgastemp"
    F_E_OUTTEMP = "f_e_outtemp"
    F_E_PUSH = "f_e_push"
    F_E_WATERFULL = "f_e_waterfull"
    F_E_UPMACHINE = "f_e_upmachine"
    F_E_DWMACHINE = "f_e_dwmachine"
    F_E_FILTERCLEAN = "f_e_filterclean"
    F_E_WETSENSOR = "f_e_wetsensor"
    F_E_TUBETEMP = "f_e_tubetemp"
    F_E_TEMP = "f_e_temp"
    F_E_PUMP = "f_e_pump"
    F_E_EXHAUST_HIGHTEMP = "f_e_exhaust_hightemp"
    F_E_HIGH_PRESSURE = "f_e_high_pressure"
    F_E_LOW_PRESSURE = "f_e_low_pressure"
    F_E_WIRE_DRIVE = "f_e_wire_drive"
    F_E_COILTEMP = "f_e_coiltemp"
    F_E_ENV_TEMP = "f_e_env_temp"
    F_E_EXHAUST = "f_e_exhaust"
    F_E_INWATER = "f_e_inwater"
    F_E_WATER_TANK = "f_e_water_tank"
    F_E_RETURN_AIR = "f_e_return_air"
    F_E_OUTWATER = "f_e_outwater"
    F_E_SOLAR_TEMPERATURE = "f_e_solar_temperature"
    F_E_COMPRESSOR_OVERLOAD = "f_e_compressor_overload"
    F_E_EXCESSIVE_CURRENT = "f_e_excessive_current"
    F_E_FAN_FAULT = "f_e_fan_fault"
    F_E_DISPLAYCOM_FAULT = "f_e_displaycom_fault"
    F_E_UPWATERTANK_FAULT = "f_e_upwatertank_fault"
    F_E_DOWNWATERTANK_FAULT = "f_e_downwatertank_fault"
    F_E_SUCTIONTEMP_FAULT = "f_e_suctiontemp_fault"
    F_E_E2DATA_FAULT = "f_e_e2data_fault"
    F_E_DRIVECOM_FAULT = "f_e_drivecom_fault"
    F_E_DRIVE_FAULT = "f_e_drive_fault"
    F_E_RETURNWATERTEMP_FAULT = "f_e_returnwatertemp_fault"
    F_E_CLOCKCHIP_FAULT = "f_e_clockchip_fault"
    F_E_EANODE_FAULT = "f_e_eanode_fault"
    F_E_POWERMODULE_FAULT = "f_e_powermodule_fault"
    F_E_FAN_FAULT_TIP = "f_e_fan_fault_tip"
    F_E_PRESSURESENSOR_FAULT_TIP = "f_e_pressuresensor_fault_tip"
    F_E_TEMPFAULT_SOLARWATER_TIP = "f_e_tempfault_solarwater_tip"
    F_E_TEMPFAULT_MIXEDWATER_TIP = "f_e_tempfault_mixedwater_tip"
    F_E_TEMPFAULT_BALANCE_WATERTANK_TIP = "f_e_tempfault_balance_watertank_tip"
    F_E_TEMPFAULT_EHEATING_OUTLET_TIP = "f_e_tempfault_eheating_outlet_tip"
    F_E_TEMPFAULT_REFRIGERANT_OUTLET_TIP = "f_e_tempfault_refrigerant_outlet_tip"
    F_E_TEMPFAULT_REFRIGERANT_INLET_TIP = "f_e_tempfault_refrigerant_inlet_tip"
    F_E_INWATERPUMP_TIP = "f_e_inwaterpump_tip"
    F_E_OUTEEPROM_TIP = "f_e_outeeprom_tip"


# Operation Modes
MODE_AUTO = "auto"
MODE_COOL = "cool"
MODE_DRY = "dry"
MODE_FAN_ONLY = "fan_only"
MODE_HEAT = "heat"
MODE_ECO = "eco"
MODE_BOOST = "boost"
OPERATION_MODE_ECO  = "eco"
OPERATION_MODE_VACATION = "vacation"
# Fan Modes
FAN_AUTO = "auto"
FAN_ULTRA_LOW = "ultra_low"
SFAN_ULTRA_LOW = "中低"
FAN_LOW = "low"
FAN_MEDIUM = "medium"
FAN_HIGH = "high"
FAN_ULTRA_HIGH = "ultra_high"
SFAN_ULTRA_HIGH = "中高"

# Message Types
class MessageType:
    """Message type constants."""
    DEVICE_STATUS = "status_devicestatus"
    DEVICE_NOTIFY = "device_to_app_notify"

# AC Types
class ACType:
    """AC type constants."""
    SPLIT_AC = "split_ac"
    WINDOW_AC = "window_ac"
    PORTABLE_AC = "portable_ac"
    LIGHT_COMMERCIAL_AC = "light_commercial_ac"
    DEHUMIDIFIER = "dehumidifier"
    DUCKED_TYPE_AC = "ducked_type_ac"
    DHW = "dhw"

@dataclass
class DeviceConfiguration:
    """Device configuration class."""
    min_temp: float = DEFAULT_MIN_TEMP
    max_temp: float = DEFAULT_MAX_TEMP
    target_temp_step: float = 1.0
    fan_modes: list[str] = None
    swing_modes: list[str] = None
    features: int = (
        ClimateEntityFeature.TARGET_TEMPERATURE
        | ClimateEntityFeature.FAN_MODE
        | ClimateEntityFeature.SWING_MODE
    )
    hvac_modes: list[HVACMode] = None
    temperature_unit: str = "°C"

    def __post_init__(self):
        """Set default values for optional fields."""
        if self.fan_modes is None:
            self.fan_modes = ["auto", "high", "medium", "low"]
        if self.swing_modes is None:
            self.swing_modes = [SWING_OFF, SWING_VERTICAL]
        if self.hvac_modes is None:
            self.hvac_modes = [
                HVACMode.OFF,
                HVACMode.AUTO,
                HVACMode.COOL,
                HVACMode.DRY,
                HVACMode.FAN_ONLY,
                HVACMode.HEAT,
            ]


# 海信洗衣机运行阶段状态字典
HISENSE_WASHING_MACHINE_RUNNING_PHASE = {
    0: "NOT_AVAILABLE",        # 不可用
    1: "WEIGHING",             # 称重
    2: "PRE_WASHING",          # 预洗
    3: "WASHING",              # 洗涤
    4: "RINSING",              # 漂洗
    5: "SOFTEN",               # 柔顺
    6: "ANTI_CREASE",          # 防皱
    7: "SPINNING",             # 脱水
    8: "DRYING",               # 烘干
    9: "AIR",                  # 空气洗
    10: "PROGRAM_END",         # 程序结束
    11: "DELAYING",            # 延时
    12: "AI",                  # AI模式
    13: "UNBALANCE",           # 不平衡
    14: "WIND_DRYING",         # 风干
    15: "PRE_SOAK",            # 预浸泡
    16: "PUMP_CLEAN"           # 泵清洁/筒自洁
}
HISENSE_DRYER_MACHINE_RUNNING_PHASE = {
    0: "NOT_AVAILABLE",        # 不可用
    1: "DELAYING",            # 延时
    2: "DRYING",              # 烘干
    3: "COOL_DOWN",           # 冷却
    4: "ANTI_CREASE",         # 防皱
    5: "PROGRAM_END",         # 程序结束
    6: "PRE_HEAT",            # 预热
    7: "WRINKLE_CARE"          # 除皱护理
}
G_DRYER_MACHINE_RUNNING_PHASE = {
    0: "Not available",
    1: "Ready",
    2: "Delay",
    3: "Time dry",
    4: "Humidity dry",
    5: "Extra dry",
    6: "Extra dry function",
    7: "Steam",
    8: "Cool down",
    9: "AntiCrease",
    10: "Air",
    11: "Finished",
    12: "Canceled"
}

dryer_error_dict = {
    "0": "正常",
    "1": "门锁打开。请关好门后按启停键继续运行，如仍有问题请拨打售后服务电话400-611-1111",
    "2": "F40 压缩机故障。请拔下插头，等待3秒钟后重新插上电源开机。如仍有问题请拨打售后服务电话400-611-1111",
    "3": "排水泵故障。请拔下插头，等待3秒钟后重新插上电源开机。如仍有问题请拨打售后服务电话400-611-1111",
    "4": "F50 压缩机排气传感器故障。请拔下插头，等待3秒钟后重新插上电源开机。如仍有问题请拨打售后服务电话400-611-1111",
    "5": "F51 回风温度传感器故障。请拔下插头，等待3秒钟后重新插上电源开机。如仍有问题请拨打售后服务电话400-611-1111",
    "6": "F21 显示与主控通信故障。请拔下插头，等待3秒钟后重新插上电源开机。如仍有问题请拨打售后服务电话400-611-1111",
    "7": "主控EEPROM故障。请拔下插头，等待3秒钟后重新插上电源开机。如仍有问题请拨打售后服务电话400-611-1111",
    "8": "储水盒溢水报警。请拔下插头，等待3秒钟后重新插上电源开机。如仍有问题请拨打售后服务电话400-611-1111",
    "9": "蒸汽发生器缺水.请加水后按启停键继续运行，如仍有问题请拨打售后服务电话400-611-1111",
    "10": "F42 蒸汽发生器浮子故障。请拔下插头，等待3秒钟后重新插上电源开机。如仍有问题请拨打售后服务电话400-611-1111",
    "11": "湿度传感器故障。请拔下插头，等待3秒钟后重新插上电源开机。如仍有问题请拨打售后服务电话400-611-1111",
    "12": "冷凝水盒满。请将冷凝水盒中水倒掉，按启停键继续运行",
    "13": "预留",
    "14": "F22 电机通讯故障。请拔下插头，等待3秒钟后重新插上电源开机。如仍有问题请拨打售后服务电话400-611-1111",
    "15": "F06 电机异常。请拔下插头，等待3秒钟后重新插上电源开机。如仍有问题请拨打售后服务电话400-611-1111",
    "16": "F07 IPM温度过高。请拔下插头，等待3秒钟后重新插上电源开机。如仍有问题请拨打售后服务电话400-611-1111",
    "17": "F08 电机过流。请拔下插头，等待3秒钟后重新插上电源开机。如仍有问题请拨打售后服务电话400-611-1111",
    "18": "F09 电压过高或过低。请拔下插头，等待3秒钟后重新插上电源开机。如仍有问题请拨打售后服务电话400-611-1111",
    "19": "F10 电机缺相。请拔下插头，等待3秒钟后重新插上电源开机。如仍有问题请拨打售后服务电话400-611-1111",
    "20": "F11 变频器硬件故障。请拔下插头，等待3秒钟后重新插上电源开机。如仍有问题请拨打售后服务电话400-611-1111",
    "21": "F12 变频器单片机复位。请拔下插头，等待3秒钟后重新插上电源开机。如仍有问题请拨打售后服务电话400-611-1111",
    "22": "F180 风机过压报警。请拔下插头，等待3秒钟后重新插上电源开机。如仍有问题请拨打售后服务电话400-611-1111",
    "23": "F181 风机欠压报警。请拔下插头，等待3秒钟后重新插上电源开机。如仍有问题请拨打售后服务电话400-611-1111",
    "24": "F182 风机过流报警。请拔下插头，等待3秒钟后重新插上电源开机。如仍有问题请拨打售后服务电话400-611-1111",
    "25": "F183 风机过热报警。请拔下插头，等待3秒钟后重新插上电源开机。如仍有问题请拨打售后服务电话400-611-1111",
    "26": "F184 风机故障。请拔下插头，等待3秒钟后重新插上电源开机。如仍有问题请拨打售后服务电话400-611-1111",
    "27": "F185 风机通讯故障。请拔下插头，等待3秒钟后重新插上电源开机。如仍有问题请拨打售后服务电话400-611-1111",
    "28": "辅热温度传感器异常。请拔下插头，等待3秒钟后重新插上电源开机。如仍有问题请拨打售后服务电话400-611-1111",
}

dryer_error_dict_en = {
    "0": "No error",
    "1": "Door is open. Please close the door and press the start/stop button to continue running. If the problem persists, please call the customer service hotline 400-611-1111",
    "2": "F40 compressor fault. Please unplug the power cord, wait for 3 seconds, and then plug in the power cord to turn on the dryer. If the problem persists, please call the customer service hotline 400-611-1111",
    "3": "Drain pump fault. Please unplug the power cord, wait for 3 seconds, and then plug in the power cord to turn on the dryer. If the problem persists, please call the customer service hotline 400-611-1111",
    "4": "F50 compressor exhaust sensor fault. Please unplug the power cord, wait for 3 seconds, and then plug in the power cord to turn on the dryer. If the problem persists, please call the customer service hotline 400-611-1111",
    "5": "F51 return air temperature sensor fault. Please unplug the power cord, wait for 3 seconds, and then plug in the power cord to turn on the dryer. If the problem persists, please call the customer service hotline 400-611-1111",
    "6": "F21 display and master communication fault. Please unplug the power cord, wait for 3 seconds, and then plug in the power cord to turn on the dryer. If the problem persists, please call the customer service hotline 400-611-1111",
    "7": "Master EEPROM fault. Please unplug the power cord, wait for 3 seconds, and then plug in the power cord to turn on the dryer. If the problem persists, please call the customer service hotline 400-611-1111",
    "8": "Water box overflow alarm. Please unplug the power cord, wait for 3 seconds, and then plug in the power cord to turn on the dryer. If the problem persists, please call the customer service hotline 400-611-1111",
    "9": "Water box empty alarm. Please add water to the water box and press the start/stop button to continue running. If the problem persists, please call the customer service hotline 400-611-1111",
    "10": "F42 steam generator float fault. Please unplug the power cord, wait for 3 seconds, and then plug in the power cord to turn on the dryer. If the problem persists, please call the customer service hotline 400-611-1111",
    "11": "Humidity sensor fault. Please unplug the power cord, wait for 3 seconds, and then plug in the power cord to turn on the dryer. If the problem persists, please call the customer service hotline 400-611-1111",
    "12": "Condensation water box is full. Please empty the water from the condensation water box and press the start/stop button to continue running",
    "13": "Reserved",
    "14": "F22 motor communication fault. Please unplug the power cord, wait for 3 seconds, and then plug in the power cord to turn on the dryer. If the problem persists, please call the customer service hotline 400-611-1111",
    "15": "F06 motor anomaly. Please unplug the power cord, wait for 3 seconds, and then plug in the power cord to turn on the dryer. If the problem persists, please call the customer service hotline 400-611-1111",
    "16": "F07 IPM temperature too high. Please unplug the power cord, wait for 3 seconds, and then plug in the power cord to turn on the dryer. If the problem persists, please call the customer service hotline 400-611-1111",
    "17": "F08 motor overcurrent. Please unplug the power cord, wait for 3 seconds, and then plug in the power cord to turn on the dryer. If the problem persists, please call the customer service hotline 400-611-1111",
    "18": "F09 voltage too high or too low. Please unplug the power cord, wait for 3 seconds, and then plug in the power cord to turn on the dryer. If the problem persists, please call the customer service hotline 400-611-1111",
    "19": "F10 motor phase loss. Please unplug the power cord, wait for 3 seconds, and then plug in the power cord to turn on the dryer. If the problem persists, please call the customer service hotline 400-611-1111",
    "20": "F11 frequency converter hardware fault. Please unplug the power cord, wait for 3 seconds, and then plug in the power cord to turn on the dryer. If the problem persists, please call the customer service hotline 400-611-1111",
    "21": "F12 frequency converter MCU reset. Please unplug the power cord, wait for 3 seconds, and then plug in the power cord to turn on the dryer. If the problem persists, please call the customer service hotline 400-611-1111",
    "22": "F180 fan overvoltage alarm. Please unplug the power cord, wait for 3 seconds, and then plug in the power cord to turn on the dryer. If the problem persists, please call the customer service hotline 400-611-1111",
    "23": "F181 fan undervoltage alarm. Please unplug the power cord, wait for 3 seconds, and then plug in the power cord to turn on the dryer. If the problem persists, please call the customer service hotline 400-611-1111",
    "24": "F182 fan overcurrent alarm. Please unplug the power cord, wait for 3 seconds, and then plug in the power cord to turn on the dryer. If the problem persists, please call the customer service hotline 400-611-1111",
    "25": "F183 fan overheating alarm. Please unplug the power cord, wait for 3 seconds, and then plug in the power cord to turn on the dryer. If the problem persists, please call the customer service hotline 400-611-1111",
    "26": "F184 fan fault. Please unplug the power cord, wait for 3 seconds, and then plug in the power cord to turn on the dryer. If the problem persists, please call the customer service hotline 400-611-1111",
    "27": "F185 fan communication fault. Please unplug the power cord, wait for 3 seconds, and then plug in the power cord to turn on the dryer. If the problem persists, please call the customer service hotline 400-611-1111",
    "28": "Auxiliary heating temperature sensor anomaly. Please unplug the power cord, wait for 3 seconds, and then plug in the power cord to turn on the dryer. If the problem persists, please call the customer service hotline 400-611-1111",
}
wm_error_dict = {
    "0": "正常",
    "1": "进水异常。请接上进水管，打开水龙头，点击启动键，或清理进水阀。如仍有问题请拨打售后服务电话",
    "2": "水位开关溢水报警。水位过高，点击启动键继续运行。如仍有问题请拨打售后服务电话",
    "3": "排水异常。请清理排水泵内异物。如仍有问题请拨打售后服务电话",
    "4": "水加热管异常。拔下插头，等待3秒钟后重新插上电源开机，如仍有问题请拨打售后服务电话",
    "5": "温度传感器异常。拔下插头，等待3秒钟后重新插上电源开机，如仍有问题请拨打售后服务电话",
    "6": "电机异常。拔下插头，等待3秒钟后重新插上电源开机，如仍有问题请拨打售后服务电话",
    "7": "IPM温度过高。拔下插头，等待3秒钟后重新插上电源开机，如仍有问题请拨打售后服务电话",
    "8": "电机过流。拔下插头，等待3秒钟后重新插上电源开机，如仍有问题请拨打售后服务电话",
    "9": "电压过高或过低。拔下插头，等待3秒钟后重新插上电源开机，如仍有问题请拨打售后服务电话",
    "10": "电机缺相。拔下插头，等待3秒钟后重新插上电源开机，如仍有问题请拨打售后服务电话",
    "11": "变频器硬件故障。拔下插头，等待3秒钟后重新插上电源开机，如仍有问题请拨打售后服务电话",
    "12": "变频器单片机复位。拔下插头，等待3秒钟后重新插上电源开机，如仍有问题请拨打售后服务电话",
    "13": "电磁门锁锁门异常。请关好门再试一试，如仍有问题请拨打售后服务电话",
    "14": "电磁门锁解锁异常。拔下插头，等待3秒钟后重新插上电源开机。或使用机器下部排水泵盖内的拉环手工开门；如仍有问题请拨打售后服务电话",
    "15": "出风温度传感器故障。拔下插头，等待3秒钟后重新插上电源开机。如仍有问题请拨打售后服务电话",
    "16": "回风温度传感器故障。拔下插头，等待3秒钟后重新插上电源开机。如仍有问题请拨打售后服务电话",
    "17": "加热管开路故障。拔下插头，等待3秒钟后重新插上电源开机。如仍有问题请拨打售后服务电话",
    "18": "风机故障。拔下插头，等待3秒钟后重新插上电源开机。如仍有问题请拨打售后服务电话",
    "21": "显示板与电源板通讯异常。拔下插头，等待3秒钟后重新插上电源开机，如仍有问题请拨打售后服务电话",
    "22": "电机通讯故障。拔下插头，等待3秒钟后重新插上电源开机，如仍有问题请拨打售后服务电话",
    "23": "水位传感器异常。拔下插头，等待3秒钟后重新插上电源开机，如仍有问题请拨打售后服务电话",
    "24": "溢水报警。拔下插头，等待3秒钟后重新插上电源开机，如仍有问题请拨打售后服务电话",
    "99": "皂盒未关闭。请关闭皂盒。如仍有问题请拨打售后服务电话",
    "100": "Unb不平衡报警。拔下插头，等待3秒钟后重新插上电源开机，如仍有问题请拨打售后服务电话",
    "180": "风机过压报警。拔下插头，等待3秒钟后重新插上电源开机。如仍有问题请拨打售后服务电话",
    "181": "风机欠压报警。拔下插头，等待3秒钟后重新插上电源开机。如仍有问题请拨打售后服务电话",
    "182": "风机过流报警。拔下插头，等待3秒钟后重新插上电源开机。如仍有问题请拨打售后服务电话",
    "183": "风机过热报警。拔下插头，等待3秒钟后重新插上电源开机。如仍有问题请拨打售后服务电话",
    "184": "风机故障。拔下插头，等待3秒钟后重新插上电源开机。如仍有问题请拨打售后服务电话",
    "185": "风机通讯故障。拔下插头，等待3秒钟后重新插上电源开机。如仍有问题请拨打售后服务电话",
    "200": "洗涤液不足。请及时添加",
    "201": "洗涤液不足。柔顺剂不足，请及时添加",
    "202": "洗涤液不足。洗涤液和柔顺剂不足，请及时添加",
    "203": "运行结束。请及时取出衣物",
}

wm_error_dict_en = {
"0": "No error",
"1": "Water inlet anomaly. Please check that the faucet is completely turned on or clean the inlet valve strainer according to the User's Manual.",
"2": "Water level switch overflow alarm. The water level is too high, click the start button to continue running. If you still have questions, please contact after-sales service number.",
"3": "Drainage anomaly. Please check whether the filter at the draining pump is blocked according to the User's Manual.",
"4": "Water heating pipe anomaly. Unplug the plug, wait for 3 seconds and then plug in the power again. If there are still problems, please contact the after-sales service number.",
"5": "Temperature sensor anomaly. Unplug the plug, wait for 3 seconds and then plug in the power again. If there are still problems, please contact the after-sales service number.",
"6": "Abnormal motor. Disconnect the plug, wait for 3 seconds and then plug it back in and turn it on. If there is still a problem, please call the after-sales service",
"7": "Too high IPM temperature. Disconnect the plug, wait for 3 seconds and then plug it back in and turn it on. If there is still a problem, please call the after-sales service",
"8": "Motor over current. Disconnect the plug, wait for 3 seconds and then plug it back in and turn it on. If there is still a problem, please call the after-sales service",
"9": "Too high or too low voltage. Disconnect the plug, wait for 3 seconds and then plug it back in and turn it on. If there is still a problem, please call the after-sales service",
"10": "Motor phase loss. Disconnect the plug, wait for 3 seconds and then plug it back in and turn it on. If there is still a problem, please call the after-sales service",
"11": "Check that the hose is free from kinks and sharp bends. If the problem persists, contact after-sales service for assistance.",
"12": "Check that the water tap is on. Check that the outer filter on the inlet hose is not blocked. If the problem persists, contact after-sales service for assistance.",
"13": "Abnormal locking of the electromagnetic door lock. Please close the door and try again. If there are still problems, please contact after-sales service.",
"14": "Unlocking of door lock anomaly. Please pull the door and press Start/Pause button to unlock it again. Or use the pull ring in the drainage pump cover at the lower part of the machine to open the door manually; If you still have questions, please call the after-sales service number.",
"15": "Air outlet temperature sensor failure. Unplug the plug, wait for 3 seconds and then plug in the power again to start the machine. If you still have questions, please call the after-sales service number.",
"16": "Return air temperature sensor failure. Unplug the plug, wait for 3 seconds and then plug in the power again to start the machine. If you still have questions, please call the after-sales service number.",
"17": "Heating pipe open circuit fault. Unplug the plug, wait for 3 seconds and then plug in the power again to start the machine. If you still have questions, please call the after-sales service number.",
"18": "Fan motor locked. Unplug the power cord, wait for 3 seconds, then reconnect and restart. If the fault persists, contact after-sales service.",
"21": "Communication fault between display and main control. Disconnect the plug, wait for 3 seconds and then plug it back in and turn it on. If there is still a problem, please call the after-sales service",
"22": "Motor communication fault. Disconnect the plug, wait for 3 seconds and then plug it back in and turn it on. If there is still a problem, please call the after-sales service",
"23": "Water level sensor anomaly. Unplug the plug, wait for 3 seconds and then plug in the power again to start the machine. If you still have questions, please call the after-sales service number.",
"24": "Flood Alarm. Click the start button to continue running. If you still have questions, please call the after-sales service number.",
"99": "Soap box not closed. Please close the soap box. If you still have questions, please call the after-sales service number.",
"100": "Unbalance alarm. Disconnect the plug, wait for 3 seconds and then plug it back in and turn it on. If there is still a problem, please call the after-sales service",
"180": "Fan overvoltage alarm. Disconnect the plug, wait for 3 seconds and then plug it back in and turn it on. If there is still a problem, please call the after-sales service",
"181": "Fan undervoltage alarm. Disconnect the plug, wait for 3 seconds and then plug it back in and turn it on. If there is still a problem, please call the after-sales service",
"182": "Fan overcurrent alarm. Disconnect the plug, wait for 3 seconds and then plug it back in and turn it on. If there is still a problem, please call the after-sales service",
"183": "Fan overheating alarm. Disconnect the plug, wait for 3 seconds and then plug it back in and turn it on. If there is still a problem, please call the after-sales service",
"184": "Fan fault. Disconnect the plug, wait for 3 seconds and then plug it back in and turn it on. If there is still a problem, please call the after-sales service",
"185": "Fan communication fault. Disconnect the plug, wait for 3 seconds and then plug it back in and turn it on. If there is still a problem, please call the after-sales service",
"200": "Insufficient washing liquid, please add in time."
}


asko_wm_error_map = {
    "0": "None",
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
    "Error_36": "No communication UI and PMCU"
}
asko_td_error_map = {
    "0": "None",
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
    "Error_18": "Steam heater overheat - Temperature on NTC3 reached higher temperature as set Steam_Heater_LimitTemp."
}
