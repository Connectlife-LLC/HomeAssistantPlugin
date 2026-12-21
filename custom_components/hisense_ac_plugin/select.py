"""Platform for Hisense AC select integration."""
from __future__ import annotations

import datetime
import logging
import time
from typing import Any, Callable

from homeassistant.components.select import SelectEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.helpers.event import async_track_state_change_event
from homeassistant.core import Event
from homeassistant.helpers.dispatcher import callback

from . import notification
from .const import DOMAIN, StatusKey
from .coordinator import HisenseACPluginDataUpdateCoordinator
from .api import HisenseApiClient
from .models import DeviceInfo as HisenseDeviceInfo


_LOGGER = logging.getLogger(__name__)

# Define select types
SELECT_TYPES = {
    "DelayEndTime_select": {
        "key": "DelayEndTime",
        "name": "预约",
        "description": "预约",
        "icon": "mdi:timer-outline",
    },
    "DelayEndTime_Hour_select": {
        "key": "DelayEndTime_Hour",
        "name": "预约",
        "description": "延迟结束时间（小时）",
        "icon": "mdi:timer-outline",
    },
    # "DelayEndTime_Minute_select": {
    #     "key": "DelayEndTime_Minute",
    #     "name": "延迟结束时间（分钟）",
    #     "description": "延迟结束时间（分钟）",
    #     "icon": "mdi:timer-outline",
    # },
}




async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the Hisense AC select platform."""
    coordinator: HisenseACPluginDataUpdateCoordinator = hass.data[DOMAIN][config_entry.entry_id]

    try:
        # Get devices from coordinator
        devices = coordinator.data
        _LOGGER.debug("Setting up selectes with coordinator data: %s", devices)

        if not devices:
            _LOGGER.warning("No devices found in coordinator data")
            return

        entities = []
        for device_id, device in devices.items():
            _LOGGER.debug("Processing device for selectes: %s", device.to_dict())

            if isinstance(device, HisenseDeviceInfo):
                if device.is_wm() or device.is_dryer():
                    for select_type, select_info in SELECT_TYPES.items():
                        parser = coordinator.api_client.parsers.get(device.device_id)
                        if not parser:
                            continue
                        _LOGGER.debug("attribute = %s, parser = %s", select_info["key"], parser.attributes)
                        if device.has_attribute(select_info["key"], parser):
                            _LOGGER.debug(
                                "Adding %s select for device: %s",
                                select_info["name"],
                                device.name
                            )
                            _LOGGER.debug("当前设备endflag: %s: %s", device.feature_code, device.status.get("endflag", "0"))
                            current_lang = hass.config.language
                            translations = hass.data.get(f"{DOMAIN}.translations", {}).get(current_lang, {})
                            _CLOSE = translations.get("close", "close")
                            _MINUTE = translations.get("min", "min")
                            _HOUR = translations.get("h", "h")
                            if (select_info["key"] == "DelayEndTime" or select_info["key"] == "DelayEndTime_Hour") and (device.type_code == "025" or device.type_code == "030")  and device.status.get("endflag", "0") != "3" and device.status.get("ModelFlag") != "7S":
                                program_data = coordinator.api_client.programs.get(device.device_id)
                                # 遍历program_data，提取functionkey和functionname创建新字典                                
                                endTime_options = {}
                                if program_data:
                                    for func in program_data:
                                        # 支持不同的键名格式
                                        func_key = func.get("functionkey") or func.get("functionKey")
                                        if func_key == "Selected_program_ID":
                                            function_value_list = func.get("functionValueList")
                                            if function_value_list:
                                                for item in function_value_list:
                                                    # 从item对象获取值，而不是func对象
                                                    item_key = item.get("functionValue")
                                                    functionParameterList = item.get("functionParameterList")
                                                    # 取程序的预约时间
                                                    if item_key  == device.status.get("Selected_program_ID"):
                                                        for param in functionParameterList:
                                                            if param.get("parameterKey") == "DelayEndTime" or param.get("parameterKey") == "DelayEndTime_Hour" or param.get("parameterId") == 5537:
                                                                param_value_list = param.get("paramValueList")
                                                                if param_value_list:
                                                                   for param_value in param_value_list:
                                                                    if device.status.get("endflag", "0") == "0" or device.status.get("endflag", "0") == "":
                                                                       param_value_id = param_value.get("paramValue")
                                                                       if param_value_id != "0" and int(param_value.get("paramValue"))*60 < int(device.status.get("Selected_program_total_time_in_minutes", "0")):
                                                                          continue
                                                                       param_value_name = param_value_id == "0" and _CLOSE or param_value.get("paramValueName") + _HOUR
                                                                       _LOGGER.debug("param_value_id: %s,param_value_name:%s",param_value_id,param_value_name)
                                                                       endTime_options[param_value_id] = param_value_name
                                                                    elif device.status.get("endflag", "0") == "1":
                                                                        param_value_id = param_value.get("paramValue")
                                                                        if param_value_id != "0" and int(param_value.get("paramValue"))*60 < int(device.status.get("Selected_program_total_time_in_minutes", "0")):
                                                                          continue
                                                                        param_value_name = param_value_id == "0" and _CLOSE or param_value.get("paramValueName") + _HOUR
                                                                        if device.status.get("DelayEndTime_Minute", "0") != "0":
                                                                             param_value_name = param_value_id == "0" and _CLOSE or param_value.get("paramValueName") + _HOUR + device.status.get("DelayEndTime_Minute", "0") + _MINUTE
                                                                        endTime_options[param_value_id] = param_value_name
                                if device.status.get("endflag", "0") == "2":
                                    # def safe_int(val):
                                    #     try:
                                    #         return int(val)
                                    #     except (ValueError, TypeError):
                                    #         return 0
                                    # # 1. 读取并转换设备当前的延迟结束时间（小时/分钟）
                                    # delay_h = safe_int(device.status.get("DelayEndTime", 0) if device.type_code == "025" else device.status.get("DelayEndTime_Hour", 0))
                                    # delay_m = safe_int(device.status.get("DelayEndTime_Minute", 0))

                                    # # 2. 将当前延迟时间转为总分钟数，方便比较
                                    # current_delay_total = delay_h * 60 + delay_m

                                    # # 4. 遍历小时（0-24）和指定分钟（0、30），筛选有效选项
                                    # for hour in range(25):
                                    #     for minute in [0, 30]:
                                    #         # 计算当前遍历时间的总分钟数
                                    #         current_time_total = hour * 60 + minute
                                            
                                    #         # 核心条件：仅保留 ≥ 当前延迟时间的选项
                                    #         if current_time_total >= current_delay_total:
                                    #             if hour == 24 and minute == 30:
                                    #                 continue
                                    #             # 按原有规则设置显示文本
                                    #             if hour == 0 and minute == 0:
                                    #                 # 0:0 特殊处理为"关闭"
                                    #                 endTime_options[f"{hour}:{minute}"] = _CLOSE
                                    #             elif minute == 0:
                                    #                 # 分钟为0（且非0:0）显示为"Xh"
                                    #                 endTime_options[f"{hour}:{minute}"] = f"{hour}h"
                                    #             else:
                                    #                 # 分钟为30显示为"Xh : 30min"
                                    #                 endTime_options[f"{hour}:{minute}"] = f"{hour}h : {minute}min"
                                    _LOGGER.debug("end2endTime_options %s", endTime_options)
                                else:
                                    if not endTime_options:
                                        for hour in range(24):
                                            endTime_options[hour] = f"{hour}h"
                                # 将function_map作为value_map传递给传感器 Selected_program_total_time_in_minutes 程序运行时间

                                entity = HisenseSelect(
                                    coordinator,
                                    device,
                                    select_type,
                                    select_info,
                                    endTime_options,
                                )
                                entities.append(entity)
                                _LOGGER.debug("endTime_options %s", endTime_options)
                else:
                    _LOGGER.warning(
                        "Skipping unsupported device: %s-%s (%s)",
                        getattr(device, 'type_code', None),
                        getattr(device, 'feature_code', None),
                        getattr(device, 'name', None)
                    )

        if not entities:
            _LOGGER.warning("No supported selectes found")
            return

        _LOGGER.debug("Adding %d select entities", len(entities))
        async_add_entities(entities)

    except Exception as err:
        _LOGGER.error("Failed to set up select platform: %s", err)
        raise

class HisenseSelect(CoordinatorEntity, SelectEntity):
    """Representation of a Hisense AC select entity."""

    _attr_has_entity_name = True
    _debounce_delay = 10

    def __init__(
        self,
        coordinator: HisenseACPluginDataUpdateCoordinator,
        device: HisenseDeviceInfo,
        select_type: str,
        select_info: dict,
        options: dict,
        # expected_value: str = None  # 新增参数
    ) -> None:
        """Initialize the select entity."""
        super().__init__(coordinator)
        self._last_action_time = 0  # 上次操作时间
        self.device = device
        self.cached = False
        self.feature_code = device.feature_code
        self._select_info = select_info
        self._device_id = device.puid
        self._select_type = select_type
        self._select_key = select_info["key"]
        self._options = options
        self._attr_options = list(options.values()) if options else []
        # ✅ 必选：当前值（需在 _attr_options 中）
        self._attr_current_option = options.get(device.status.get(self._select_key), self._attr_options[0] if self._attr_options else None)
        _LOGGER.debug("select init, %s, %s, %s", self._select_key, device.status.get(self._select_key), self._attr_current_option)
        self._attr_unique_id = f"{device.device_id}_{select_type}"
        self._attr_name = select_info["name"]
        self._last_cloud_value = None  # 新增：存储最后一次云端推送的状态值
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, device.device_id)},
            name=device.name,
            manufacturer=device.brand,
            model=f"{device.type_name} ",
        )
        self._attr_icon = select_info["icon"]
        self._attr_entity_registry_enabled_default = True
        self._attr_translation_key = select_info.get("translation_key")
        # self._expected_value = expected_value  # 新增属性
        # 独立的本地防跳变状态
        self._pending_state = None  # None/True/False
        self._pending_state_time = 0
        self._debounce_delay = 10#防跳变限制时间
        self.buttun = False

        _LOGGER.debug("select init, %s", self._attr_device_info)
        _LOGGER.debug("device_name = %s, attr_options = %s, attr_current_option = %s, select_key = %s",self.device.name, self._attr_options, self._attr_current_option, self._select_key)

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
        _LOGGER.debug("设备状态变化事件: %s", event.data)
        new_state = event.data.get("new_state")
        if new_state:
            # 动态更新实体名称
            # self._update_entity_name()
            # 使用 hass.add_job 安全地调度更新到事件循环线程
            self.hass.add_job(self._async_schedule_update)

    async def _async_schedule_update(self):
        """异步调度更新实体状态，同时处理防跳变逻辑。"""
        self.async_schedule_update_ha_state(True)



    @property
    def name(self) -> str:
        """动态获取翻译后的名称"""
        hass = self.hass
        translation_key = self._select_type  # 使用开关类型作为键
        current_lang = hass.config.language
        translations = hass.data.get(f"{DOMAIN}.translations", {}).get(current_lang, {})
        translated_name = translations.get(translation_key, self._select_info["name"])
        return translated_name
    @property
    def _device(self):
        """Get current device data from coordinator."""
        return self.coordinator.get_device(self._device_id)

    @property
    def available(self) -> bool:

        _LOGGER.debug("设备 %s 是否可用: %s", self.feature_code, self._device.is_onOff)  # 调用方法并获取返回值
        if not self._device or not self._device.is_online or not self._device.is_onOff:
            return False
        if (self._device.type_code == "030" or self._device.type_code == "025") and (self._device.status.get("machine_status") == "2" or self._device.status.get("machine_status") == "3"):
            return False
        return True

    @property
    def current_option(self) -> str:

        hass = self.hass
        current_lang = hass.config.language
        translations = hass.data.get(f"{DOMAIN}.translations", {}).get(current_lang, {})
        _CLOSE = translations.get("close", "close")
        if not self._device:
            return None
        if self._attr_options is None:
            return None
        if self._options is None or not self._options:
            return None
        key_value = self._device.status.get(self._select_key, "0")
        if self._device.status.get("endflag", "0") == "2":
            hour = self._device.status.get(self._select_key)
            minute = self._device.status.get("DelayEndTime_Minute", "0")
            key_value = f"{hour}:{minute}"
            _LOGGER.debug("endflag2refresh device: %s, key_value: %s", self._device.name, key_value)
        value = self._options.get(key_value, self._attr_options[0])
        _LOGGER.debug("refresh device: %s, select: %s, current = %s", self._device.name, self._select_key, value)
        return value

    @property
    def options(self) -> list[str]:
        """返回可用的选项列表。"""
        hass = self.hass
        current_lang = hass.config.language
        translations = hass.data.get(f"{DOMAIN}.translations", {}).get(current_lang, {})
        _LOGGER.debug("Looking up translation for language: %s", current_lang)
        _CLOSE = translations.get("close", "close")
        _HOUR = translations.get("h", "h")
        _MINUTE = translations.get("min", "min")
        endTime_options = {}
        if (self._select_key == "DelayEndTime" or self._select_key == "DelayEndTime_Hour") and (self._device.type_code == "025" or self._device.type_code == "030")  and self._device.status.get("endflag", "0") not in ["3", "2"] and self._device.status.get("ModelFlag") != "7S":
            program_data = self.coordinator.api_client.programs.get(self._device.device_id)
            # 遍历program_data，提取functionkey和functionname创建新字典                                
            if program_data:
                for func in program_data:
                    # 支持不同的键名格式
                    func_key = func.get("functionkey") or func.get("functionKey")
                    if func_key == "Selected_program_ID":
                        function_value_list = func.get("functionValueList")
                        if function_value_list:
                            for item in function_value_list:
                                # 从item对象获取值，而不是func对象
                                item_key = item.get("functionValue")
                                functionParameterList = item.get("functionParameterList")
                                # 取程序的预约时间
                                if item_key  == self._device.status.get("Selected_program_ID"):
                                    for param in functionParameterList:
                                        if param.get("parameterKey") == "DelayEndTime" or param.get("parameterKey") == "DelayEndTime_Hour" or param.get("parameterId") == 5537:
                                            param_value_list = param.get("paramValueList")
                                            if param_value_list:
                                                for param_value in param_value_list:
                                                    if self._device.status.get("endflag", "0") == "0" or self._device.status.get("endflag", "0") == "":
                                                        param_value_id = param_value.get("paramValue")
                                                        if param_value_id != "0" and int(param_value.get("paramValue"))*60 <= int(self._device.status.get("Selected_program_total_time_in_minutes", "0")):
                                                            continue
                                                        param_value_name = param_value_id == "0" and _CLOSE or param_value.get("paramValueName") + _HOUR
                                                        _LOGGER.debug("param_value_id: %s,param_value_name:%s",param_value_id,param_value_name)
                                                        endTime_options[param_value_id] = param_value_name
                                                    elif self._device.status.get("endflag", "0") == "1":
                                                        param_value_id = param_value.get("paramValue")
                                                        if param_value_id != "0" and int(param_value.get("paramValue"))*60 < int(self._device.status.get("Selected_program_total_time_in_minutes", "0")):
                                                            continue
                                                        param_value_name = param_value_id == "0" and _CLOSE or param_value.get("paramValueName") + _HOUR
                                                        if self._device.status.get("DelayEndTime_Minute", "0") != "0":
                                                                param_value_name = param_value_id == "0" and _CLOSE or param_value.get("paramValueName") + _HOUR + self._device.status.get("DelayEndTime_Minute", "0") + _MINUTE
                                                        endTime_options[param_value_id] = param_value_name
        elif self._device.status.get("endflag", "0") == "2":
            def safe_int(val):
                try:
                    return int(val)
                except (ValueError, TypeError):
                    return 0
            endTime_options["0"] = _CLOSE
            # 1. 读取并转换设备当前的延迟结束时间（小时/分钟）
            delay_h = safe_int(self._device.status.get("DelayEndTime", 0) if self._device.type_code == "025" else self._device.status.get("DelayEndTime_Hour", 0))
            delay_m = safe_int(self._device.status.get("DelayEndTime_Minute", 0))
            program_total_m = safe_int(self._device.status.get("Selected_program_total_time_in_minutes", 0))
            # 2. 将当前延迟时间转为总分钟数，方便比较
            current_delay_total = program_total_m
            # 4. 遍历小时（0-24）和指定分钟（0、30），筛选有效选项
            for hour in range(25):
                for minute in [0, 30]:
                    # 计算当前遍历时间的总分钟数
                    current_time_total = hour * 60 + minute
                    
                    # 核心条件：仅保留 ≥ 当前延迟时间的选项
                    if current_time_total > current_delay_total:
                        if hour == 24 and minute == 30:
                            continue
                        # 按原有规则设置显示文本
                        if hour == 0 and minute == 0:
                            # 0:0 特殊处理为"关闭"
                            endTime_options[f"{hour}:{minute}"] = _CLOSE
                        elif minute == 0:
                            # 分钟为0（且非0:0）显示为"Xh"
                            endTime_options[f"{hour}:{minute}"] = f"{hour}{_HOUR}"
                        else:
                            # 分钟为30显示为"Xh : 30min"
                            endTime_options[f"{hour}:{minute}"] = f"{hour}{_HOUR} : {minute}{_MINUTE}"
        else:
            if not endTime_options:
                for hour in range(24):
                    endTime_options[hour] = f"{hour}h"
        self._options = endTime_options
        self._attr_options = list(endTime_options.values()) if endTime_options else []
        return self._attr_options

    async def async_select_option(self, option: str) -> None:
        _LOGGER.debug("async select option: %s", option)

        if not self._device:
            _LOGGER.error("Device not found for select option change")
            return

        # Map option string to device value
        value_map = {v: k for k, v in self._options.items()}
        value = value_map.get(option)

        if value is None:
            _LOGGER.error("Invalid option %s for select %s", option, self._select_type)
            return
        # Set the value using the coordinator
        try:
            if self._device.status.get("endflag", "0") == "2":
                hour = value.split(":")[0]
                minute = value.split(":")[1]
                await self.coordinator.async_control_device(
                    self._device_id,
                    {self._select_key: hour, "DelayEndTime_Minute": minute}
                )
            else:
                await self.coordinator.async_control_device(
                    self._device_id,
                    {self._select_key: value}
                )
            # Update the local state immediately
            # 强制更新状态
            await self.async_update_ha_state(force_refresh=True)
        except Exception as err:
            _LOGGER.error("Failed to set select option: %s", err)
            raise




