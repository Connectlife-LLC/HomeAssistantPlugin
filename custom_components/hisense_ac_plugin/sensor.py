"""Platform for Hisense AC sensor integration."""
from __future__ import annotations

import logging
from datetime import datetime
import time


from homeassistant.components.sensor import (
    SensorEntity,
    SensorDeviceClass,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.helpers.event import async_track_state_change_event
from homeassistant.core import Event
from homeassistant.helpers.dispatcher import callback
from homeassistant.const import (
    UnitOfTemperature,
    UnitOfEnergy,
    UnitOfVolume
)

from .api import HisenseApiClient
from .const import (
    DOMAIN,
    StatusKey,
    dryer_error_dict,
    wm_error_dict,
    wm_error_dict_en,
    dryer_error_dict_en,
    ATTR_INDOOR_TEMPERATURE,
    ATTR_ENERGY_CONSUMPTION,
    HISENSE_WASHING_MACHINE_RUNNING_PHASE,
    HISENSE_DRYER_MACHINE_RUNNING_PHASE,
)
from .models import DeviceInfo as HisenseDeviceInfo
from .coordinator import HisenseACPluginDataUpdateCoordinator

_LOGGER = logging.getLogger(__name__)

# Define sensor types
SENSOR_TYPES = {
    # "indoor_temperature": {
    #     "key": StatusKey.TEMPERATURE,
    #     "name": "Indoor Temperature",
    #     "icon": "mdi:thermometer",
    #     "device_class": SensorDeviceClass.TEMPERATURE,
    #     "state_class": SensorStateClass.MEASUREMENT,
    #     "unit": UnitOfTemperature.CELSIUS,
    #     "description": "Current indoor temperature"
    # },
    "power_consumption": {
        "key": StatusKey.CONSUMPTION,  # 现在是electric
        "name": "Power Consumption",
        "icon": "mdi:flash",
        "device_class": SensorDeviceClass.ENERGY,
        "state_class": SensorStateClass.TOTAL_INCREASING,
        "unit": UnitOfEnergy.KILO_WATT_HOUR,
        "description": "Accumulated power consumption"
    },
    "indoor_humidity": {
        "key": StatusKey.FHUMIDITY,  # 使用设备特定的键名
        "name": "Indoor Humidity",
        "icon": "mdi:water-percent",  # 使用湿度相关的图标
        "device_class": SensorDeviceClass.HUMIDITY,  # 使用正确的设备类
        "state_class": SensorStateClass.MEASUREMENT,  # 使用正确的状态类
        "unit": "%",  # 使用百分比作为单位
        "description": "Current indoor humidity"  # 更新描述
    },
    # "water_tank_temp": {
    #     "key": StatusKey.WATER_TANK_TEMP,  # 使用设备特定的键名
    #     "name": "Water Tank Temp",  # 水箱温度
    #     "icon": "mdi:thermometer",  # 使用温度相关的图标
    #     "device_class": SensorDeviceClass.TEMPERATURE,  # 使用正确的设备类
    #     "state_class": SensorStateClass.MEASUREMENT,  # 使用正确的状态类
    #     "unit": UnitOfTemperature.CELSIUS,  # 使用摄氏度作为单位
    #     "description": "Current water tank temperature"  # 更新描述
    # },
    "in_water_temp": {
        "key": StatusKey.IN_WATER_TEMP,  # 使用设备特定的键名
        "name": "In Water Temp",  # 进水口温度
        "icon": "mdi:thermometer",  # 使用温度相关的图标
        "device_class": SensorDeviceClass.TEMPERATURE,  # 使用正确的设备类
        "state_class": SensorStateClass.MEASUREMENT,  # 使用正确的状态类
        "unit": UnitOfTemperature.CELSIUS,  # 使用摄氏度作为单位
        "description": "Current in water temperature"  # 更新描述
    },
    "out_water_temp": {
        "key": StatusKey.OUT_WATER_TEMP,  # 使用设备特定的键名
        "name": "Out Water Temp",  # 出水口温度
        "icon": "mdi:thermometer",  # 使用温度相关的图标
        "device_class": SensorDeviceClass.TEMPERATURE,  # 使用正确的设备类
        "state_class": SensorStateClass.MEASUREMENT,  # 使用正确的状态类
        "unit": UnitOfTemperature.CELSIUS,  # 使用摄氏度作为单位
        "description": "Current out water temperature"  # 更新描述
    },
    "f_zone1water_temp1": {
        "key": StatusKey.ZONE1WATER_TEMP1,  # 使用设备特定的键名
        "name": "温区1实际值",  # 温区1实际值
        "icon": "mdi:thermometer",  # 使用温度相关的图标
        "device_class": SensorDeviceClass.TEMPERATURE,  # 使用正确的设备类
        "state_class": SensorStateClass.MEASUREMENT,  # 使用正确的状态类
        "unit": UnitOfTemperature.CELSIUS,  # 使用摄氏度作为单位
        "description": "Current out water temperature"  # 更新描述
    },
    "f_zone2water_temp2": {
        "key": StatusKey.ZONE2WATER_TEMP2,  # 使用设备特定的键名
        "name": "温区2实际值",  # 温区2实际值
        "icon": "mdi:thermometer",  # 使用温度相关的图标
        "device_class": SensorDeviceClass.TEMPERATURE,  # 使用正确的设备类
        "state_class": SensorStateClass.MEASUREMENT,  # 使用正确的状态类
        "unit": UnitOfTemperature.CELSIUS,  # 使用摄氏度作为单位
        "description": "Current out water temperature"  # 更新描述
    },
    "f_e_intemp": {
        "key": StatusKey.F_E_INTEMP,
        "name": "室内温度传感器故障",
        "icon": "mdi:alert",
        "device_class": SensorDeviceClass.ENUM,
        "state_class": None,
        "unit": None,
        "description": "室内温度传感器故障"
    },
    "f_e_incoiltemp": {
        "key": StatusKey.F_E_INCOILTEMP,
        "name": "室内盘管温度传感器故障",
        "icon": "mdi:alert",
        "device_class": SensorDeviceClass.ENUM,
        "state_class": None,
        "unit": None,
        "description": "室内盘管温度传感器故障"
    },
    "f_e_inhumidity": {
        "key": StatusKey.F_E_INHUMIDITY,
        "name": "室内湿度传感器故障",
        "icon": "mdi:alert",
        "device_class": SensorDeviceClass.ENUM,
        "state_class": None,
        "unit": None,
        "description": "室内湿度传感器故障"
    },
    "f_e_infanmotor": {
        "key": StatusKey.F_E_INFANMOTOR,
        "name": "室内风机电机运转异常故障",
        "icon": "mdi:alert",
        "device_class": SensorDeviceClass.ENUM,
        "state_class": None,
        "unit": None,
        "description": "室内风机电机运转异常故障"
    },
    "f_e_arkgrille": {
        "key": StatusKey.F_E_ARKGRILLE,
        "name": "柜机格栅保护告警",
        "icon": "mdi:alert",
        "device_class": SensorDeviceClass.ENUM,
        "state_class": None,
        "unit": None,
        "description": "柜机格栅保护告警"
    },
    "f_e_invzero": {
        "key": StatusKey.F_E_INVZERO,
        "name": "室内电压过零检测故障",
        "icon": "mdi:alert",
        "device_class": SensorDeviceClass.ENUM,
        "state_class": None,
        "unit": None,
        "description": "室内电压过零检测故障"
    },
    "f_e_incom": {
        "key": StatusKey.F_E_INCOM,
        "name": "室内外通信故障",
        "icon": "mdi:alert",
        "device_class": SensorDeviceClass.ENUM,
        "state_class": None,
        "unit": None,
        "description": "室内外通信故障"
    },
    "f_e_indisplay": {
        "key": StatusKey.F_E_INDISPLAY,
        "name": "室内控制板与显示板通信故障",
        "icon": "mdi:alert",
        "device_class": SensorDeviceClass.ENUM,
        "state_class": None,
        "unit": None,
        "description": "室内控制板与显示板通信故障"
    },
    "f_e_inkeys": {
        "key": StatusKey.F_E_INKEYS,
        "name": "室内控制板与按键板通信故障",
        "icon": "mdi:alert",
        "device_class": SensorDeviceClass.ENUM,
        "state_class": None,
        "unit": None,
        "description": "室内控制板与按键板通信故障"
    },
    "f_e_inwifi": {
        "key": StatusKey.F_E_INWIFI,
        "name": "WIFI控制板与室内控制板通信故障",
        "icon": "mdi:alert",
        "device_class": SensorDeviceClass.ENUM,
        "state_class": None,
        "unit": None,
        "description": "WIFI控制板与室内控制板通信故障"
    },
    "f_e_inele": {
        "key": StatusKey.F_E_INELE,
        "name": "室内控制板与室内电量板通信故障",
        "icon": "mdi:alert",
        "device_class": SensorDeviceClass.ENUM,
        "state_class": None,
        "unit": None,
        "description": "室内控制板与室内电量板通信故障"
    },
    "f_e_ineeprom": {
        "key": StatusKey.F_E_INEEPROM,
        "name": "室内控制板EEPROM出错",
        "icon": "mdi:alert",
        "device_class": SensorDeviceClass.ENUM,
        "state_class": None,
        "unit": None,
        "description": "室内控制板EEPROM出错"
    },
    "f_e_outeeprom": {
        "key": StatusKey.F_E_OUTEEPROM,
        "name": "室外EEPROM出错",
        "icon": "mdi:alert",
        "device_class": SensorDeviceClass.ENUM,
        "state_class": None,
        "unit": None,
        "description": "室外EEPROM出错"
    },
    "f_e_outcoiltemp": {
        "key": StatusKey.F_E_OUTCOILTEMP,
        "name": "室外盘管温度传感器故障",
        "icon": "mdi:alert",
        "device_class": SensorDeviceClass.ENUM,
        "state_class": None,
        "unit": None,
        "description": "室外盘管温度传感器故障"
    },
    "f_e_outgastemp": {
        "key": StatusKey.F_E_OUTGASTEMP,
        "name": "排气温度传感器故障",
        "icon": "mdi:alert",
        "device_class": SensorDeviceClass.ENUM,
        "state_class": None,
        "unit": None,
        "description": "排气温度传感器故障"
    },
    "f_e_outtemp": {
        "key": StatusKey.F_E_OUTTEMP,
        "name": "室外环境温度传感器故障",
        "icon": "mdi:alert",
        "device_class": SensorDeviceClass.ENUM,
        "state_class": None,
        "unit": None,
        "description": "室外环境温度传感器故障"
    },
    "f_e_push": {
        "key": StatusKey.F_E_PUSH,
        "name": "推送故障",
        "icon": "mdi:alert",
        "device_class": SensorDeviceClass.ENUM,
        "state_class": None,
        "unit": None,
        "description": "推送故障"
    },
    "f_e_waterfull": {
        "key": StatusKey.F_E_WATERFULL,
        "name": "水满报警",
        "icon": "mdi:alert",
        "device_class": SensorDeviceClass.ENUM,
        "state_class": None,
        "unit": None,
        "description": "水满报警"
    },
    "f_e_upmachine": {
        "key": StatusKey.F_E_UPMACHINE,
        "name": "室内（上部）直流风机电机运转异常故障",
        "icon": "mdi:alert",
        "device_class": SensorDeviceClass.ENUM,
        "state_class": None,
        "unit": None,
        "description": "室内（上部）直流风机电机运转异常故障"
    },
    "f_e_dwmachine": {
        "key": StatusKey.F_E_DWMACHINE,
        "name": "室外（下部）直流风机电机运转异常故障",
        "icon": "mdi:alert",
        "device_class": SensorDeviceClass.ENUM,
        "state_class": None,
        "unit": None,
        "description": "室外（下部）直流风机电机运转异常故障"
    },
    "f_e_filterclean": {
        "key": StatusKey.F_E_FILTERCLEAN,
        "name": "过滤网清洁告警",
        "icon": "mdi:alert",
        "device_class": SensorDeviceClass.ENUM,
        "state_class": None,
        "unit": None,
        "description": "过滤网清洁告警"
    },
    "f_e_wetsensor": {
        "key": StatusKey.F_E_WETSENSOR,
        "name": "湿敏传感器故障",
        "icon": "mdi:alert",
        "device_class": SensorDeviceClass.ENUM,
        "state_class": None,
        "unit": None,
        "description": "湿敏传感器故障"
    },
    "f_e_tubetemp": {
        "key": StatusKey.F_E_TUBETEMP,
        "name": "管温传感器故障",
        "icon": "mdi:alert",
        "device_class": SensorDeviceClass.ENUM,
        "state_class": None,
        "unit": None,
        "description": "管温传感器故障"
    },
    "f_e_temp": {
        "key": StatusKey.F_E_TEMP,
        "name": "室温传感器故障",
        "icon": "mdi:alert",
        "device_class": SensorDeviceClass.ENUM,
        "state_class": None,
        "unit": None,
        "description": "室温传感器故障"
    },
    "f_e_pump": {
        "key": StatusKey.F_E_PUMP,
        "name": "水泵故障",
        "icon": "mdi:alert",
        "device_class": SensorDeviceClass.ENUM,
        "state_class": None,
        "unit": None,
        "description": "水泵故障"
    },
    "f_e_exhaust_hightemp": {
        "key": StatusKey.F_E_EXHAUST_HIGHTEMP,
        "name": "排气温度过高",
        "icon": "mdi:alert",
        "device_class": SensorDeviceClass.ENUM,
        "state_class": None,
        "unit": None,
        "description": "排气温度过高"
    },
    "f_e_high_pressure": {
        "key": StatusKey.F_E_HIGH_PRESSURE,
        "name": "高压故障",
        "icon": "mdi:alert",
        "device_class": SensorDeviceClass.ENUM,
        "state_class": None,
        "unit": None,
        "description": "高压故障"
    },
    "f_e_low_pressure": {
        "key": StatusKey.F_E_LOW_PRESSURE,
        "name": "低压故障",
        "icon": "mdi:alert",
        "device_class": SensorDeviceClass.ENUM,
        "state_class": None,
        "unit": None,
        "description": "低压故障"
    },
    "f_e_wire_drive": {
        "key": StatusKey.F_E_WIRE_DRIVE,
        "name": "通信故障",
        "icon": "mdi:alert",
        "device_class": SensorDeviceClass.ENUM,
        "state_class": None,
        "unit": None,
        "description": "通信故障"
    },
    "f_e_coiltemp": {
        "key": StatusKey.F_E_COILTEMP,
        "name": "盘管温度传感器故障",
        "icon": "mdi:alert",
        "device_class": SensorDeviceClass.ENUM,
        "state_class": None,
        "unit": None,
        "description": "盘管温度传感器故障"
    },
    "f_e_env_temp": {
        "key": StatusKey.F_E_ENV_TEMP,
        "name": "环境温度传感器故障",
        "icon": "mdi:alert",
        "device_class": SensorDeviceClass.ENUM,
        "state_class": None,
        "unit": None,
        "description": "环境温度传感器故障"
    },
    "f_e_exhaust": {
        "key": StatusKey.F_E_EXHAUST,
        "name": "排气温度传感器故障",
        "icon": "mdi:alert",
        "device_class": SensorDeviceClass.ENUM,
        "state_class": None,
        "unit": None,
        "description": "排气温度传感器故障"
    },
    "f_e_inwater": {
        "key": StatusKey.F_E_INWATER,
        "name": "进水温度传感器故障",
        "icon": "mdi:alert",
        "device_class": SensorDeviceClass.ENUM,
        "state_class": None,
        "unit": None,
        "description": "进水温度传感器故障"
    },
    "f_e_water_tank": {
        "key": StatusKey.F_E_WATER_TANK,
        "name": "水箱温度传感器故障",
        "icon": "mdi:alert",
        "device_class": SensorDeviceClass.ENUM,
        "state_class": None,
        "unit": None,
        "description": "水箱温度传感器故障"
    },
    "f_e_return_air": {
        "key": StatusKey.F_E_RETURN_AIR,
        "name": "回气温度传感器故障",
        "icon": "mdi:alert",
        "device_class": SensorDeviceClass.ENUM,
        "state_class": None,
        "unit": None,
        "description": "回气温度传感器故障"
    },
    "f_e_outwater": {
        "key": StatusKey.F_E_OUTWATER,
        "name": "出水温度传感器故障",
        "icon": "mdi:alert",
        "device_class": SensorDeviceClass.ENUM,
        "state_class": None,
        "unit": None,
        "description": "出水温度传感器故障"
    },
    "f_e_solar_temperature": {
        "key": StatusKey.F_E_SOLAR_TEMPERATURE,
        "name": "太阳能温度传感器故障",
        "icon": "mdi:alert",
        "device_class": SensorDeviceClass.ENUM,
        "state_class": None,
        "unit": None,
        "description": "太阳能温度传感器故障"
    },
    "f_e_compressor_overload": {
        "key": StatusKey.F_E_COMPRESSOR_OVERLOAD,
        "name": "压缩机过载",
        "icon": "mdi:alert",
        "device_class": SensorDeviceClass.ENUM,
        "state_class": None,
        "unit": None,
        "description": "压缩机过载"
    },
    "f_e_excessive_current": {
        "key": StatusKey.F_E_EXCESSIVE_CURRENT,
        "name": "电流过大",
        "icon": "mdi:alert",
        "device_class": SensorDeviceClass.ENUM,
        "state_class": None,
        "unit": None,
        "description": "电流过大"
    },
    "f_e_fan_fault": {
        "key": StatusKey.F_E_FAN_FAULT,
        "name": "风机故障",
        "icon": "mdi:alert",
        "device_class": SensorDeviceClass.ENUM,
        "state_class": None,
        "unit": None,
        "description": "风机故障"
    },
    "f_e_displaycom_fault": {
        "key": StatusKey.F_E_DISPLAYCOM_FAULT,
        "name": "显示板通信故障",
        "icon": "mdi:alert",
        "device_class": SensorDeviceClass.ENUM,
        "state_class": None,
        "unit": None,
        "description": "显示板通信故障"
    },
    "f_e_upwatertank_fault": {
        "key": StatusKey.F_E_UPWATERTANK_FAULT,
        "name": "水箱上部温度传感器故障",
        "icon": "mdi:alert",
        "device_class": SensorDeviceClass.ENUM,
        "state_class": None,
        "unit": None,
        "description": "水箱上部温度传感器故障"
    },
    "f_e_downwatertank_fault": {
        "key": StatusKey.F_E_DOWNWATERTANK_FAULT,
        "name": "水箱下部温度传感器故障",
        "icon": "mdi:alert",
        "device_class": SensorDeviceClass.ENUM,
        "state_class": None,
        "unit": None,
        "description": "水箱下部温度传感器故障"
    },
    "f_e_suctiontemp_fault": {
        "key": StatusKey.F_E_SUCTIONTEMP_FAULT,
        "name": "吸气温度传感器故障",
        "icon": "mdi:alert",
        "device_class": SensorDeviceClass.ENUM,
        "state_class": None,
        "unit": None,
        "description": "吸气温度传感器故障"
    },
    "f_e_e2data_fault": {
        "key": StatusKey.F_E_E2DATA_FAULT,
        "name": "EEPROM数据故障",
        "icon": "mdi:alert",
        "device_class": SensorDeviceClass.ENUM,
        "state_class": None,
        "unit": None,
        "description": "EEPROM数据故障"
    },
    "f_e_drivecom_fault": {
        "key": StatusKey.F_E_DRIVECOM_FAULT,
        "name": "驱动板通信故障",
        "icon": "mdi:alert",
        "device_class": SensorDeviceClass.ENUM,
        "state_class": None,
        "unit": None,
        "description": "驱动板通信故障"
    },
    "f_e_drive_fault": {
        "key": StatusKey.F_E_DRIVE_FAULT,
        "name": "驱动板故障",
        "icon": "mdi:alert",
        "device_class": SensorDeviceClass.ENUM,
        "state_class": None,
        "unit": None,
        "description": "驱动板故障"
    },
    "f_e_returnwatertemp_fault": {
        "key": StatusKey.F_E_RETURNWATERTEMP_FAULT,
        "name": "回水温度传感器故障",
        "icon": "mdi:alert",
        "device_class": SensorDeviceClass.ENUM,
        "state_class": None,
        "unit": None,
        "description": "回水温度传感器故障"
    },
    "f_e_clockchip_fault": {
        "key": StatusKey.F_E_CLOCKCHIP_FAULT,
        "name": "时钟芯片故障",
        "icon": "mdi:alert",
        "device_class": SensorDeviceClass.ENUM,
        "state_class": None,
        "unit": None,
        "description": "时钟芯片故障"
    },
    "f_e_eanode_fault": {
        "key": StatusKey.F_E_EANODE_FAULT,
        "name": "电子阳极故障",
        "icon": "mdi:alert",
        "device_class": SensorDeviceClass.ENUM,
        "state_class": None,
        "unit": None,
        "description": "电子阳极故障"
    },
    "f_e_powermodule_fault": {
        "key": StatusKey.F_E_POWERMODULE_FAULT,
        "name": "电量模块故障",
        "icon": "mdi:alert",
        "device_class": SensorDeviceClass.ENUM,
        "state_class": None,
        "unit": None,
        "description": "电量模块故障"
    },
    "f_e_fan_fault_tip": {
        "key": StatusKey.F_E_FAN_FAULT_TIP,
        "name": "外风机故障",
        "icon": "mdi:alert",
        "device_class": SensorDeviceClass.ENUM,
        "state_class": None,
        "unit": None,
        "description": "外风机故障"
    },
    "f_e_pressuresensor_fault_tip": {
        "key": StatusKey.F_E_PRESSURESENSOR_FAULT_TIP,
        "name": "压力传感器故障",
        "icon": "mdi:alert",
        "device_class": SensorDeviceClass.ENUM,
        "state_class": None,
        "unit": None,
        "description": "压力传感器故障"
    },
    "f_e_tempfault_solarwater_tip": {
        "key": StatusKey.F_E_TEMPFAULT_SOLARWATER_TIP,
        "name": "太阳能水温感温故障",
        "icon": "mdi:alert",
        "device_class": SensorDeviceClass.ENUM,
        "state_class": None,
        "unit": None,
        "description": "太阳能水温感温故障"
    },
    "f_e_tempfault_mixedwater_tip": {
        "key": StatusKey.F_E_TEMPFAULT_MIXEDWATER_TIP,
        "name": "混水感温故障",
        "icon": "mdi:alert",
        "device_class": SensorDeviceClass.ENUM,
        "state_class": None,
        "unit": None,
        "description": "混水感温故障"
    },
    "f_e_tempfault_balance_watertank_tip": {
        "key": StatusKey.F_E_TEMPFAULT_BALANCE_WATERTANK_TIP,
        "name": "平衡水箱感温故障",
        "icon": "mdi:alert",
        "device_class": SensorDeviceClass.ENUM,
        "state_class": None,
        "unit": None,
        "description": "平衡水箱感温故障"
    },
    "f_e_tempfault_eheating_outlet_tip": {
        "key": StatusKey.F_E_TEMPFAULT_EHEATING_OUTLET_TIP,
        "name": "内置电加热出水感温故障",
        "icon": "mdi:alert",
        "device_class": SensorDeviceClass.ENUM,
        "state_class": None,
        "unit": None,
        "description": "内置电加热出水感温故障"
    },
    "f_e_tempfault_refrigerant_outlet_tip": {
        "key": StatusKey.F_E_TEMPFAULT_REFRIGERANT_OUTLET_TIP,
        "name": "冷媒出口温感故障",
        "icon": "mdi:alert",
        "device_class": SensorDeviceClass.ENUM,
        "state_class": None,
        "unit": None,
        "description": "冷媒出口温感故障"
    },
    "f_e_tempfault_refrigerant_inlet_tip": {
        "key": StatusKey.F_E_TEMPFAULT_REFRIGERANT_INLET_TIP,
        "name": "冷媒进口温感故障",
        "icon": "mdi:alert",
        "device_class": SensorDeviceClass.ENUM,
        "state_class": None,
        "unit": None,
        "description": "冷媒进口温感故障"
    },
    "f_e_inwaterpump_tip": {
        "key": StatusKey.F_E_INWATERPUMP_TIP,
        "name": "内置水泵故障",
        "icon": "mdi:alert",
        "device_class": SensorDeviceClass.ENUM,
        "state_class": None,
        "unit": None,
        "description": "内置水泵故障"
    },
    "f_e_outeeprom_tip": {
        "key": StatusKey.F_E_OUTEEPROM_TIP,
        "name": "外机EEPROM故障",
        "icon": "mdi:alert",
        "device_class": SensorDeviceClass.ENUM,
        "state_class": None,
        "unit": None,
        "description": "外机EEPROM故障"
    }
}

DRYER_SENSOR_TYPES = {
    "Selected_program_ID": {
        "key": "Selected_program_ID",
        "name": "程序",
        "description": "程序",
        "icon": "mdi:format-list-bulleted",
    },
    "washing_machine_energy_consumption_show": {
        "key": "f_power_consumption",  # 使用设备特定的键名
        "name": "Total Energy",
        "icon": "mdi:flash",
        "device_class": SensorDeviceClass.ENERGY,
        "state_class": SensorStateClass.TOTAL,
        "unit": UnitOfEnergy.KILO_WATT_HOUR,
        "description": "Accumulated energy consumption"
    },
    "washing_machine_energy_consumption": {
        "key": "Electricit_consumption_int",  # 使用设备特定的键名
        "name": "Total Energy",
        "icon": "mdi:flash",
        "device_class": SensorDeviceClass.ENERGY,
        "state_class": SensorStateClass.TOTAL_INCREASING,
        "unit": UnitOfEnergy.KILO_WATT_HOUR,
        "description": "Accumulated energy consumption",
    },
    "machine_status": {
        "key": "machine_status",
        "name": "状态",
        "icon": "mdi:tumble-dryer",
        "description": "状态"
    },
    "Appliance_status": {
        "key": "Appliance_status",
        "name": "状态",
        "icon": "mdi:tumble-dryer",
        "description": "状态"
    },
    "Selected_program_remaining_time_in_minutes": {
        "key": "Selected_program_remaining_time_in_minutes",
        "name": "剩余时间（分钟）",
        "icon": "mdi:clock-time-five-outline",
        "description": "剩余时间（分钟）",
        "unit": None
    },

    "error_code": {
        "key": "error_code",
        "name": "错误",
        "icon": "mdi:alert-circle",
        "device_class": SensorDeviceClass.ENUM,
        "description": "错误"
    }

}

WM_SENSOR_TYPES = {
    # "washing_machine_running_status": {
    #     "key": StatusKey.WASHING_RUNNING_STATUS,
    #     "name": "Running Status",
    #     "icon": "mdi:washing-machine",
    #     "device_class": SensorDeviceClass.ENUM,
    #     "state_class": SensorStateClass.MEASUREMENT,
    #     "unit": None,
    #     "description": "Current running status of the washing machine"
    # },
    "washing_machine_water_consumption_show": {
        "key": "f_water_consumption",  # 使用设备特定的键名
        "name": "Total Water",
        "icon": "mdi:water",
        "device_class": SensorDeviceClass.WATER,
        "state_class": SensorStateClass.TOTAL,
        "unit": UnitOfVolume.LITERS,
        "description": "Accumulated water consumption"
    },
    "washing_machine_energy_consumption_show": {
        "key": "f_power_consumption",  # 使用设备特定的键名
        "name": "Total Energy",
        "icon": "mdi:flash",
        "device_class": SensorDeviceClass.ENERGY,
        "state_class": SensorStateClass.TOTAL,
        "unit": UnitOfEnergy.KILO_WATT_HOUR,
        "description": "Accumulated energy consumption"
    },
    "washing_machine_water_consumption": {
        "key": StatusKey.WASHING_WATER_CONSUMPTION,  # 使用设备特定的键名
        "name": "Total Water",
        "icon": "mdi:water",
        "device_class": SensorDeviceClass.WATER,
        "state_class": SensorStateClass.TOTAL_INCREASING,
        "unit": UnitOfVolume.LITERS,
        "description": "Accumulated water consumption",
    },
    "washing_machine_energy_consumption": {
        "key": StatusKey.WASHING_ENERGY_CONSUMPTION,  # 使用设备特定的键名
        "name": "Total Energy",
        "icon": "mdi:flash",
        "device_class": SensorDeviceClass.ENERGY,
        "state_class": SensorStateClass.TOTAL_INCREASING,
        "unit": UnitOfEnergy.KILO_WATT_HOUR,
        "description": "Accumulated energy consumption",
    },
    "washing_machine_remaining_time": {
        "key": StatusKey.WASHING_REMAINING_TIME,
        "name": "Remaining Time",
        "icon": "mdi:timer-outline",
        "device_class": SensorDeviceClass.ENUM,
        "state_class": SensorStateClass.MEASUREMENT,
        "unit": None,
        "description": "Remaining time for the washing cycle"
    },
    "washing_machine_spin_speed": {
        "key": StatusKey.WASHING_SPIN_SPEED,
        "name": "Spin Speed",
        "icon": "mdi:speedometer",
        "device_class": SensorDeviceClass.ENUM,
        "state_class": SensorStateClass.MEASUREMENT,
        "unit": None,
        "description": "Current spin speed of the washing machine"
    },
    "asko_washing_machine_spin_speed_model": {
        "key": StatusKey.WASHING_SPIN_SPEED_MODEL,
        "name": "Spin Speed",
        "icon": "mdi:speedometer",
        "device_class": SensorDeviceClass.ENUM,
        "state_class": SensorStateClass.MEASUREMENT,
        "unit": None,
        "description": "Current spin speed of the washing machine"
    },
    "washing_machine_auto_dose": {
        "key": StatusKey.WASHING_AUTO_DOSE,
        "name": "Auto dose",
        "icon": "mdi:weight",
        "device_class": SensorDeviceClass.ENUM,
        "state_class": SensorStateClass.MEASUREMENT,
        "unit": None,
        "description": "Autodose"
    },
    "asko_washing_machine_auto_dose": {
        "key": StatusKey.ASKO_WASHING_AUTO_DOSE,
        "name": "Auto dose",
        "icon": "mdi:weight",
        "device_class": SensorDeviceClass.ENUM,
        "state_class": SensorStateClass.MEASUREMENT,
        "unit": None,
        "description": "Autodose"
    },
    "washing_machine_machine_status": {
        "key": StatusKey.WASHING_MACHINE_STATUS,
        "name": "Status",
        "icon": "mdi:washing-machine",
        "device_class": SensorDeviceClass.ENUM,
        "state_class": SensorStateClass.MEASUREMENT,
        "unit": "",
        "description": "Overall status of the washing machine"
    },
    "asko_washing_machine_machine_status": {
        "key": StatusKey.ASKO_WASHING_MACHINE_STATUS,
        "name": "Status",
        "icon": "mdi:washing-machine",
        "device_class": SensorDeviceClass.ENUM,
        "state_class": SensorStateClass.MEASUREMENT,
        "unit": "",
        "description": "Overall status of the washing machine"
    },
    "washing_machine_error_msg": {
        "key": StatusKey.WASHING_ERROR_MSG,
        "name": "Error Message",
        "icon": "mdi:alert-circle",
        "device_class": SensorDeviceClass.ENUM,
        "description": "Error message from the washing machine"
    },
    "washing_machine_detergent_dosage": {
        "key": StatusKey.WASHING_DETERGENT_DOSAGE,
        "name": "Detergent",
        "icon": "mdi:cup",
        "device_class": SensorDeviceClass.ENUM,
        "state_class": SensorStateClass.MEASUREMENT,
        "unit": None,
        "description": "Detergent dosage of the washing machine"
    },
    "washing_machine_softener_dosage": {
        "key": StatusKey.WASHING_SOFTENER_DOSAGE,
        "name": "Softener",
        "icon": "mdi:cup",
        "device_class": SensorDeviceClass.ENUM,
        "state_class": SensorStateClass.MEASUREMENT,
        "unit": None,
        "description": "Softener dosage of the washing machine"
    },
    "asko_washing_machine_softener_dosage": {
        "key": StatusKey.ASKO_WASHING_SOFTENER_DOSAGE,
        "name": "Softener",
        "icon": "mdi:cup",
        "device_class": SensorDeviceClass.ENUM,
        "state_class": SensorStateClass.MEASUREMENT,
        "unit": None,
        "description": "Softener dosage of the washing machine"
    },
    "asko_washing_machine_detergent_dosage": {
        "key": StatusKey.ASKO_WASHING_DETERGENT_DOSAGE,
        "name": "Detergent",
        "icon": "mdi:cup",
        "device_class": SensorDeviceClass.ENUM,
        "state_class": SensorStateClass.MEASUREMENT,
        "unit": None,
        "description": "Detergent dosage of the washing machine"
    },
    "washing_machine_program_name": {
        "key": StatusKey.WASHING_PROGRAM_NAME,
        "name": "Program Name",
        "icon": "mdi:format-list-bulleted",
        "device_class": SensorDeviceClass.ENUM,
        "state_class": SensorStateClass.MEASUREMENT,
        "unit": None,
        "description": "Program name of the washing machine"
    },
    "asko_washing_machine_program_name": {
        "key": StatusKey.ASKO_WASHING_PROGRAM_NAME,
        "name": "Program Name",
        "icon": "mdi:format-list-bulleted",
        "device_class": SensorDeviceClass.ENUM,
        "state_class": SensorStateClass.MEASUREMENT,
        "unit": None,
        "description": "Program name of the washing machine"
    }           
}

async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the Hisense AC sensor platform."""
    coordinator: HisenseACPluginDataUpdateCoordinator = hass.data[DOMAIN][config_entry.entry_id]

    try:
        # Get devices from coordinator
        devices = coordinator.data
        _LOGGER.debug("Setting up sensors with coordinator data: %s", devices)

        if not devices:
            _LOGGER.warning("No devices found in coordinator data")
            return

        not_show_total = [
            "WASHING-MACHINE",
            "WASHING-MACHINE-WM22",
            "WASHING-MACHINE-WM22-B2PLUS",
            "TUMBLE-DRYER",
            "TUMBLE-DRYER-SP22",
            "TUMBLE-DRYER-TD22-B2PLUS"
            ]
        entities = []
        for device_id, device in devices.items():
            _LOGGER.debug("Processing device for sensors: %s", device.to_dict())
            if isinstance(device, HisenseDeviceInfo):
                if device.is_dryer():
                    for sensor_type, sensor_info in DRYER_SENSOR_TYPES.items():
                        parser = coordinator.api_client.parsers.get(device.device_id)
                        if device.has_attribute(sensor_info["key"], parser):
                            _LOGGER.debug(
                                "Adding  sensor for device    %s: %s",
                                device.feature_code,
                                sensor_info["name"]
                            )
                            if sensor_info["key"] == "f_power_consumption":
                                if device.feature_code.upper() in not_show_total:
                                    continue
                                if device.type_code == "025" or device.type_code == "030":
                                    continue
                            # if "error_code" == sensor_info["key"] and device.status.get("error_code") == "0":
                            #     # 030干衣机错误代码为0，为无错误，不显示
                            #     continue
                            # if sensor_info["key"].startswith("Error") and device.status.get(sensor_info["key"]) != "2":
                            #     # 032干衣机错误代码不等于2，为无错误，不显示
                            #     continue
                            # if sensor_info["key"] == "Selected_program_ID":
                            #     program_data = coordinator.api_client.programs.get(device.device_id)
                            #     # 遍历program_data，提取functionkey和functionname创建新字典
                            #     function_map = {}
                            #     if program_data:
                            #         for func in program_data:
                            #             # 支持不同的键名格式
                            #             func_key = func.get("functionkey") or func.get("functionKey")
                            #             if func_key == "Selected_program_ID":
                            #                 function_value_list = func.get("functionValueList")
                            #                 if function_value_list:
                            #                     for item in function_value_list:
                            #                         # 从item对象获取值，而不是func对象
                            #                         item_key = item.get("functionValue")
                            #                         item_name = item.get("functionValueName")
                            #                         if item_key and item_name:
                            #                             function_map[item_key] = item_name
                            #                         # 取程序的预约时间
                            #                         if item_key == "Selected_program_ID":
                            #                             default_time = item.get("defaultTime")
                            #                             if default_time:
                            #                                 function_map[item_key + "_defaultTime"] = default_time
                                # 将function_map作为value_map传递给传感器
                                entity = HisenseSensor(
                                    coordinator,
                                    device,
                                    sensor_type,
                                    sensor_info,
                                    {},
                                )
                            else:
                                entity = HisenseSensor(
                                    coordinator,
                                    device,
                                    sensor_type,
                                    sensor_info,
                                    parser.attributes.get(sensor_info["key"]).value_map,
                                )
                            entities.append(entity)
                        status_list = device.failed_data

                if device.is_devices():
                    # Add sensors for each supported feature
                    for sensor_type, sensor_info in SENSOR_TYPES.items():
                        # Check if the device supports this attribute
                        parser = coordinator.api_client.parsers.get(device.device_id)
                        if device.has_attribute(sensor_info["key"],parser):
                            if device.status.get("f_zone2_select") == "0" and sensor_type == "f_zone2water_temp2":
                                continue
                            _LOGGER.info(
                                "Adding  sensor for device    %s: %s",
                                device.feature_code,
                                sensor_info["name"]
                            )
                            # 判断是否是故障传感器
                            is_fault_sensor = sensor_info["device_class"] == SensorDeviceClass.ENUM

                            # 获取当前值
                            current_value = device.status.get(sensor_info["key"])
                            static_data = coordinator.api_client.static_data.get(device.device_id)
                            _LOGGER.info("获取到静态数据: %s: %s", device.feature_code, static_data)
                            if static_data is not None:
                                hasHumidity = static_data.get("f_humidity")
                                if sensor_info["key"] == StatusKey.FHUMIDITY and hasHumidity != "1":
                                    continue

                            # 故障传感器特殊处理：值为0或None时跳过
                            if is_fault_sensor:
                                if current_value is None or current_value == "0":
                                    continue
                            entity = HisenseSensor(
                                coordinator,
                                device,
                                sensor_type,
                                sensor_info
                            )
                            entities.append(entity)
                        status_list = device.failed_data
                        if not status_list:
                            continue
                        # 在遍历传感器类型时：
                        if sensor_type in status_list:  # 仅检查键是否存在
                            _LOGGER.info(
                                "添加告警 %s sensor for device: %s",
                                sensor_info["name"],
                                device.name
                            )
                            entity = HisenseSensor(
                                coordinator,
                                device,
                                sensor_type,
                                sensor_info
                            )
                            entities.append(entity)

                if device.is_wm():
                    for sensor_type, sensor_info in WM_SENSOR_TYPES.items():
                        # Check if the device supports this attribute
                        parser = coordinator.api_client.parsers.get(device.device_id)
                        if parser and device.has_attribute(sensor_info["key"],parser):
                            if device.status.get("f_zone2_select") == "0" and sensor_type == "f_zone2water_temp2":
                                continue
                            _LOGGER.debug(
                                "Adding  sensor for device    %s: %s",
                                device.feature_code,
                                sensor_info["name"]
                            )
                            # if "error_code" == sensor_info["key"] and device.status.get("error_code") == "0":
                            #     # 025洗衣机无错误，不显示
                            #     continue
                            # if sensor_info["key"].startswith("Error") and device.status.get(sensor_info["key"]) != "2":
                            #     # 027洗衣机错误代码不等于2，为无错误，不显示
                            #     continue
                            # if sensor_info["key"] == StatusKey.WASHING_AUTO_DOSE and (device.status.get(StatusKey.WASHING_AUTO_DOSE) == "2" or device.status.get("AutoDose_flag") == "0"):
                            #     # 自动投放等于2或AutoDose_flag等于0时，不显示
                            #     continue
                            if sensor_info["key"] == "f_power_consumption" or sensor_info["key"] == "f_water_consumption":
                                if device.feature_code.upper() in not_show_total :
                                    continue
                                if device.type_code == "025" or device.type_code == "030":
                                    continue
                            if sensor_info["key"] =="Spin_speed_rpm" and device.feature_code == "1wj120465d0w":
                                continue
                            elif sensor_info["key"] == StatusKey.ASKO_WASHING_AUTO_DOSE and (device.status.get(StatusKey.ASKO_WASHING_AUTO_DOSE) == "0"):
                                # 自动投放等于0时，不显示
                                continue
                            elif sensor_info["key"] == StatusKey.ASKO_WASHING_DETERGENT_DOSAGE and (device.status.get(StatusKey.ASKO_WASHING_AUTO_DOSE) == "0"):
                                # 状态等于0时，不显示
                                continue
                            elif sensor_info["key"] == StatusKey.ASKO_WASHING_SOFTENER_DOSAGE and (device.status.get(StatusKey.ASKO_WASHING_AUTO_DOSE) == "0"):
                                # 状态等于0时，不显示
                                continue
                            # elif sensor_info["key"] == StatusKey.WASHING_PROGRAM_NAME  or sensor_info["key"] == "Selected_program_id_status":
                            #     program_data = coordinator.api_client.programs.get(device.device_id)
                            #     # 遍历program_data，提取functionkey和functionname创建新字典
                            #     function_map = {}
                            #     if program_data:
                            #         for func in program_data:
                            #             # 支持不同的键名格式
                            #             func_key = func.get("functionkey") or func.get("functionKey")
                            #             if func_key == "Selected_program_ID" or func_key == "Selected_program_id":
                            #                 function_value_list = func.get("functionValueList")
                            #                 if function_value_list:
                            #                     for item in function_value_list:
                            #                         # 从item对象获取值，而不是func对象
                            #                         item_key = item.get("functionValue")
                            #                         item_name = item.get("functionValueName")
                            #                         if item_key and item_name:
                            #                             function_map[item_key] = item_name
                            #                         # 取程序的预约时间
                            #                         if item_key == "Selected_program_ID":
                            #                             default_time = item.get("defaultTime", "")
                            #                             if default_time:
                            #                                 function_map[item_key + "_defaultTime"] = default_time
                            #     # 将function_map作为value_map传递给传感器
                            #     entity = HisenseSensor(
                            #         coordinator,
                            #         device,
                            #         sensor_type,
                            #         sensor_info,
                            #         function_map,
                            #     )
                            #     _LOGGER.debug("program_data_function_map %s", function_map)
                            else:
                                entity = HisenseSensor(
                                    coordinator,
                                    device,
                                    sensor_type,
                                    sensor_info,
                                    parser.attributes.get(sensor_info["key"]).value_map,
                                )
                            entities.append(entity)
                        status_list = device.failed_data
            else:
                _LOGGER.warning(
                    "Skipping unsupported device: %s-%s (%s)",
                    getattr(device, 'type_code', None),
                    getattr(device, 'feature_code', None),
                    getattr(device, 'name', None)
                )

        if not entities:
            _LOGGER.warning("No supported sensors found")
            return

        _LOGGER.info("Adding %d sensor entities", len(entities))
        async_add_entities(entities)

    except Exception as err:
        _LOGGER.error("Failed to set up sensor platform: %s", err)
        raise

class HisenseSensor(CoordinatorEntity, SensorEntity):
    """Representation of a Hisense AC sensor."""
    _attr_has_entity_name = True
    _last_electric_update = None
    _last_electric_value = None

    def __init__(
            self,
            coordinator: HisenseACPluginDataUpdateCoordinator,
            device: HisenseDeviceInfo,
            sensor_type: str,
            sensor_info: dict,
            data: dict = None,
    ) -> None:
        super().__init__(coordinator)
        self._device_id = device.device_id
        self._sensor_type = sensor_type
        self._sensor_key = sensor_info["key"]
        self._sensor_info = sensor_info
        self._attr_unique_id = f"{device.device_id}_{sensor_type}"
        self._attr_name = sensor_info["name"]
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, device.device_id)},
            name=device.name,
            manufacturer=device.brand,
            model=f"{device.type_name} ",
        )
        self._attr_icon = sensor_info["icon"]
        self._attr_device_class = sensor_info.get("device_class")
        self._attr_state_class = sensor_info.get("state_class")
        if sensor_info.get("last_reset"):
            # 你的ISO 8601时间字符串
            time_str = sensor_info.get("last_reset")
            # 直接解析为带时区的datetime对象
            dt_obj = datetime.fromisoformat(time_str)
            self._attr_last_reset = dt_obj
        self._attr_native_unit_of_measurement = sensor_info.get("unit")
        self._attr_entity_registry_enabled_default = True
        self._last_electric_update = None
        self._last_electric_value = None
        self._data = data
        # 独立的本地防跳变状态
        self._pending_state = None  # None/True/False
        self._pending_state_time = 0
        self._last_action_time = 0  # 上次操作时间
        self._debounce_delay = 120  #防跳变限制时间
        self._program_end = set()  # 用于存储程序结束时间的设备ID

        _LOGGER.debug("sensor init, %s", self._attr_device_info)

    async def async_added_to_hass(self):
        """当实体被添加到 Home Assistant 时调用。"""
        await super().async_added_to_hass()
        # 订阅设备状态变化事件
        self.async_on_remove(
            async_track_state_change_event(
                self.hass,
                [self.entity_id],
                self._handle_device_state_change
            )
        )

    @callback
    def _handle_device_state_change(self, event: Event) -> None:
        """处理设备状态变化事件。"""
        _LOGGER.debug("sensor:设备状态变化事件: %s", event.data)
        new_state = event.data.get("new_state")
        if new_state:
            # 动态更新实体名称
            # self._update_entity_name()
            # 使用 hass.add_job 安全地调度更新到事件循环线程
            self.hass.add_job(self._async_schedule_update)

    async def _async_schedule_update(self):
        """异步调度更新实体状态，同时处理防跳变逻辑。"""
        current_time = time.time()

        if self._attr_device_class in [
            SensorDeviceClass.TEMPERATURE,
            SensorDeviceClass.ENERGY,
            SensorDeviceClass.WATER,
        ]:
            if not self._device.is_online:
                return
            # 检查是否处于防跳变时间窗口内
            if current_time - self._last_action_time < self._debounce_delay:
                return
            else:
                # 正常更新状态
                self.async_schedule_update_ha_state(True)
        else:
            # 其他设备类，直接更新状态
            self.async_schedule_update_ha_state(True)
    @property
    def name(self) -> str:
        """动态获取翻译后的名称"""
        hass = self.hass
        translation_key = self._sensor_type  # 使用传感器类型作为键
        current_lang = hass.config.language
        translations = hass.data.get(f"{DOMAIN}.translations", {}).get(current_lang, {})
        translated_name = translations.get(translation_key, self._sensor_info["name"])
        return translated_name

    @property
    def _device(self):
        """Get current device data from coordinator."""
        return self.coordinator.get_device(self._device_id)

    @property
    def available(self) -> bool:
        # return True
        """Return if entity is available."""
        if not super().available:  # 继承父类的可用性检查（设备在线）
            return False

        current_mode = self._device.get_status_value(StatusKey.MODE)  # 使用正确键名
        # 判断自动模式
        if current_mode in ["3"]:
            _LOGGER.debug("设备处于自动模式，温度控制不可用")
            return False
        if self._sensor_type == "f_zone2water_temp2":
            allowed_modes = {"0", "6"}  # 仅允许制热和制热+制热水模式
            if current_mode not in allowed_modes:
                return False

        return True

    @property
    def native_value(self) -> float | None | str:
        """Return the sensor value."""
        current_lang = self.hass.config.language
        translations = self.hass.data.get(f"{DOMAIN}.translations", {}).get(current_lang, {})

        if not self._device:
            return None
        value = self._device.get_status_value(self._sensor_key)
        _LOGGER.debug("native_value key: %s, value: %s", self._sensor_key, value)
        if value is None:
            return None
        # if self._sensor_key == "f_power_consumption":
        #    if self._device_id not in self.hass.data:  # your_domain：你的组件域名（如total_energy）
        #         return  0.00   # 为组件创建专属的全局字典
        #    else:
        #        return self.hass.data.get(self._device_id, {}).get("total_electricity_consumption", "0.00")
        if self._sensor_key == "Water_consumption_int":
            _LOGGER.debug("Water_consumption_int value: %s", value)
            # 水耗计算已移至 api.py 中，直接返回累计值
            water_consumption = self._device.status.get("f_water_consumption", 0.00)
            _LOGGER.debug("Water consumption from device status: %s", water_consumption)
            return water_consumption
        # Special handling for washing machine sensors
        if self._sensor_key == "Electricit_consumption_int":
            power_consumption = self._device.status.get("f_power_consumption", 0.00)
            _LOGGER.debug("Electricit_consumption_int value: %s", power_consumption)
            return power_consumption
            # device_key = f"energy_{self._device_id}"
            # dev_key = f"{self._device_id}"
            # decimalValue = self._device.get_status_value("Electricit_consumption_decimal", "0")
            # decimalValue = "{:02d}".format(int(decimalValue))
            # # Initialize current consumption value
            # current_consumption = float(f"{value}.{decimalValue}") if self._device.is_online else 0.0

            # # Use global storage in hass.data
            # if DOMAIN not in self.hass.data:
            #     self.hass.data[DOMAIN] = {}
            # if "cumulative_consumption" not in self.hass.data[DOMAIN]:
            #     self.hass.data[DOMAIN]["cumulative_consumption"] = {}
            # if "last_consumption" not in self.hass.data[DOMAIN]:
            #     self.hass.data[DOMAIN]["last_consumption"] = {}
            # if "program_end" not in self.hass.data[DOMAIN]:
            #     self.hass.data[DOMAIN]["program_end"] = set()
            # if "last_program_phase" not in self.hass.data[DOMAIN]:
            #     self.hass.data[DOMAIN]["last_program_phase"] = {}

            # # Get current cumulative value
            # if device_key not in self.hass.data[DOMAIN]["cumulative_consumption"]:
            #     self.hass.data[DOMAIN]["cumulative_consumption"][device_key] = 0.0
            
            # cumulative_consumption = self.hass.data[DOMAIN]["cumulative_consumption"][device_key]
            # program_end_set = self.hass.data[DOMAIN]["program_end"]
            # last_program_phase = self.hass.data[DOMAIN]["last_program_phase"].get(self._device_id, "")
            # current_program_phase = self._device.status.get("Current_program_phase", "")

            # # Check if program phase has changed from end to non-end
            # if last_program_phase in ["10", "5"] and current_program_phase not in ["10", "5"]:
            #     # Program has reset, clear program end flag
            #     if dev_key in program_end_set:
            #         _LOGGER.debug("Program reset detected, clearing program end flag for device %s", self._device_id)
            #         program_end_set.remove(dev_key)
            #         self.hass.data[DOMAIN]["program_end"] = program_end_set

            # # Check if device is in program end state
            # is_program_end = False
            # if (self._device.type_code == "025" and current_program_phase == "10") or \
            #    (self._device.type_code == "030" and current_program_phase == "5"):
            #     is_program_end = True

            # # Only record consumption once when program ends
            # if is_program_end and dev_key not in program_end_set:
            #     _LOGGER.info("Program ended, recording consumption for device %s: %s", self._device_id, current_consumption)
                
            #     # Add current consumption to cumulative
            #     if device_key in self.hass.data[DOMAIN]["last_consumption"]:
            #         last_consumption = self.hass.data[DOMAIN]["last_consumption"][device_key]
            #         cumulative_consumption += current_consumption
            #         # if current_consumption > last_consumption:
            #         #     # Normal increment, add the difference
            #         #     cumulative_consumption += (current_consumption - last_consumption)
            #         #     _LOGGER.debug("Added consumption difference: %s", current_consumption - last_consumption)
            #         # else:
            #         #     # If current is less than last, device counter reset, add full value
            #         #     cumulative_consumption += current_consumption
            #         #     _LOGGER.debug("Device counter reset, added full consumption: %s", current_consumption)
            #     else:
            #         # First reading, set initial cumulative value
            #         cumulative_consumption = current_consumption
            #         _LOGGER.debug("First reading, set initial consumption: %s", current_consumption)

            #     # Update stored values
            #     self.hass.data[DOMAIN]["cumulative_consumption"][device_key] = cumulative_consumption
            #     self.hass.data[DOMAIN]["last_consumption"][device_key] = current_consumption
            #     program_end_set.add(dev_key)
            #     self.hass.data[DOMAIN]["program_end"] = program_end_set
            #     self.hass.data[DOMAIN]["last_program_phase"][self._device_id] = current_program_phase
            #     self._last_action_time = time.time()
                
            #     _LOGGER.debug("累计能耗计算: 当前值=%s, 累计值=%s", current_consumption, cumulative_consumption)
            #     return cumulative_consumption
            # else:
            #     # Update last program phase
            #     self.hass.data[DOMAIN]["last_program_phase"][self._device_id] = current_program_phase
                
            #     # Return last cumulative value for non-end states or already recorded end states
            #     return cumulative_consumption
        if self._sensor_key == "Selected_program_remaining_time_in_minutes":
            if self._device.status.get("time_autoflag", 0) == "1":
                return translations.get("STATE_AUTO", "STATE_AUTO")
            else:
                return self.minutes_to_hhmm(int(value))
        # if self._sensor_type.startswith("washing_machine_"):
        #     return self._get_washing_machine_value(value)
        if self._sensor_key == "AutoDose":
            autodose_flag = self._device.status.get("AutoDose_flag", "0")
            Detergent_flag = self._device.get_status_value("Detergent_flag", "0")
            Softener_flag = self._device.get_status_value("Softer_flag", "0")
            Detergent = self._device.get_status_value("Detergent")
            Softener = self._device.get_status_value("Softener")
            if autodose_flag == "0":
                value = "0"
            # elif Detergent_flag == "0" and Softener_flag == "0":
            #     value = "0"
            # elif Detergent_flag == "1" and Softener_flag == "0":
            #    if Softener == "0":
            #         value = "0"
            # elif Softener_flag == "1" and Detergent_flag == "0":
            #     if Detergent == "0":
            #         value = "0"
            else:
                if not ((Detergent == "0") and (Softener == "0")):
                    value = "1"
            _value = self._data.get(value)
            return translations.get(_value, _value)
        if self._sensor_key == "Dose_assist_status":
            _LOGGER.info("Dose_assist_status value: %s", value)
            _value = self._data.get(value)
            return translations.get(_value, _value)
        if self._sensor_key == "Detergent":
            Detergent_flag = self._device.get_status_value("Detergent_flag", "0")
            if Detergent_flag == "0":
                value = "0"
            _value = self._data.get(value)
            return translations.get(_value, _value)
        if self._sensor_key == "Softener":
            Softener_flag = self._device.get_status_value("Softer_flag", "0")
            if Softener_flag == "0":
                value = "0"
            _value = self._data.get(value)
            return translations.get(_value, _value)
        if self._sensor_key == "machine_status":
            _value = self._data.get(value)
            if self._device.type_code == "025" or self._device.type_code == "030":
                if not self._device.is_online:
                    _value = "offline"
                else:
                    if self._device.status.get("machine_status") == "3":
                        _value = "Pause"
                    elif self._device.status.get("machine_status") == "2":
                        Current_program_phase = self._device.status.get("Current_program_phase", "0")
                        if Current_program_phase not in ["1", "2", "3", "4", "6", "7", "8", "10", "11"] and self._device.type_code == "025":
                            _value = "Running"
                        elif Current_program_phase not in ["1", "2", "5"] and self._device.type_code == "030":
                            _value = "Running"
                        elif Current_program_phase == "0":
                            if self._device.status.get("Selected_program_remaining_time_in_minutes", 0) == "0":
                                _value = "program_end"
                            else:
                                _value = "Running"
                        else:
                            if self._device.type_code == "025":
                                _value = HISENSE_WASHING_MACHINE_RUNNING_PHASE.get(int(Current_program_phase), "Running")
                            elif self._device.type_code == "030":
                                _value = HISENSE_DRYER_MACHINE_RUNNING_PHASE.get(int(Current_program_phase), "Running")
                    elif self._device.status.get("machine_status") in ["1", "0"]:
                        _value = "Standby"
                    elif self._device.status.get("machine_status") == "4":
                        _value = "Error"
                return translations.get(_value, _value)
        if self._sensor_key == "Status": # 海外洗衣机的状态
            _value = self._data.get(value)
            if self._device.type_code == "027":
                if not self._device.is_online:
                    _value = "offline"
                else:
                    if self._device.status.get("Status") == "7":
                        _value = "Pause"
                    elif self._device.status.get("Status") == "6":
                        phase_status = self._device.status.get("Current_washing_program_phase_status", "0")
                        if phase_status == "1":
                                _value = "starting_in"
                        elif phase_status == "14":
                                _value = "airing"
                        elif phase_status == "2":
                                _value = "PRE_WASHING"
                        elif phase_status == "6":
                                _value = "ANTI_CREASE"
                        elif phase_status == "13":
                                _value = "program_end"
                        else:
                                _value = "Running"
                    elif self._device.status.get("Status") in ["0", "4", "2", "3"]:
                        _value = "Standby"
                    elif self._device.status.get("Status") == "1":
                        _value = "Error"
                    elif self._device.status.get("Status") == "10":
                        _value = "program_end"
                return translations.get(_value, _value)
        if self._sensor_key == "Appliance_status": # 海外洗衣机的状态
            _value = self._data.get(value)
            if self._device.type_code == "032":
                if not self._device.is_online:
                    _value = "offline"
                else:
                    if self._device.status.get("Appliance_status") == "8":
                        _value = "Pause"
                    elif self._device.status.get("Appliance_status") == "7":
                        phase_status = self._device.status.get("Current_programphase", "0")
                        if phase_status == "2":
                                _value = "starting_in"
                        elif phase_status == "10":
                                _value = "airing"
                        elif phase_status == "9":
                            _value = "ANTI_CREASE"
                        elif phase_status == "11":
                            _value = "program_end"
                        elif phase_status in ["3", "4", "5", "6"]:
                            _value = "DRYING"
                        else:
                                _value = "Running"
                    elif self._device.status.get("Appliance_status") == "1":
                        _value = "Error"
                    elif self._device.status.get("Appliance_status") == "10":
                        _value = "program_end"
                    elif self._device.status.get("Appliance_status") == "6":
                        _value = "Standby"
                return translations.get(_value, _value)
        if self._sensor_key == "error_code":
            if current_lang == "zh-Hans":
                if self._device.type_code == "025":
                    return wm_error_dict.get(value, value)
                elif self._device.type_code == "030":
                    return dryer_error_dict.get(value, value)
            else:
                if self._device.type_code == "025":
                    return wm_error_dict_en.get(value, value)
                elif self._device.type_code == "030":
                    return dryer_error_dict_en.get(value, value)
        if self._sensor_key == "Selected_program_ID" or self._sensor_key == "Selected_program_id_status":
            return self.get_program_name(value)
        try:
            # Convert to float for numeric sensors
            if self._attr_device_class in [
                SensorDeviceClass.TEMPERATURE,
                SensorDeviceClass.ENERGY,
                SensorDeviceClass.WATER,
            ]:
                return float(value)

            if self._data:
                return self._data.get(value)

            return value
        except (ValueError, TypeError):
            _LOGGER.warning(
                "Could not convert %s value '%s' to float",
                self._attr_name,
                value
            )
            return None
    def get_program_name(self, program_id):
        program_data = self.coordinator.api_client.programs.get(self._device.device_id)
        true_program_id = program_id
        if self._device.type_code == "027":
            g_td_program_data = self.coordinator.api_client.g_td_programs.get(self._device.device_id)
            if g_td_program_data:
                for item in g_td_program_data:
                    if item.get("Program_id_status") == int(program_id):
                        true_program_id = str(item.get("Program_name_id_staus"))
        # 遍历program_data，提取functionkey和functionname创建新字典
        function_map = {}
        if program_data:
            for func in program_data:
                # 支持不同的键名格式  032Selected_program_ID  027Selected_program_id_status
                func_key = func.get("functionKey") if self._device.type_code != "027" else func.get("functionKey")
                if func_key == "Selected_program_ID" if self._device.type_code != "027" else func_key == "Selected_program_id":
                    function_value_list = func.get("functionValueList")
                    
                    if function_value_list:
                        for item in function_value_list:
                            # 从item对象获取值，而不是func对象
                            item_key = item.get("functionValue")
                            item_name = item.get("functionValueName")
                            if item_key and item_name:
                                function_map[item_key] = item_name
        
        return function_map.get(true_program_id, "")
        
    def minutes_to_hhmm(self, total_minutes):
        hass = self.hass
        current_lang = hass.config.language
        translations = hass.data.get(f"{DOMAIN}.translations", {}).get(current_lang, {})
        _HOUR = translations.get("h", "h")
        _MINUTE = translations.get("min", "min")
        # 整除60得到小时数，取余60得到剩余分钟数
        hours = total_minutes // 60
        minutes = total_minutes % 60
        # 格式化输出（确保分钟数为两位数，不足补0）
        if hours == 0:
            return f"{minutes} {_MINUTE}"
        return f"{hours} {_HOUR} {minutes:02d} {_MINUTE}"
