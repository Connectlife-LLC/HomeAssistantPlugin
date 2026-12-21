"""Platform for Hisense AC time integration."""
from __future__ import annotations


import logging
from typing import Any, Callable
from zoneinfo import ZoneInfo

from datetime import datetime, timedelta, time
from homeassistant.components.time import TimeEntity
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

# Define time types
TIME_TYPES = {
    "DelayEndTime_time_Hour": {
        "key": "DelayEndTime_7s",
        "name": "延迟",
        "description": "预约时间",
        "icon": "mdi:clock-outline",
    },
}


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the Hisense AC time platform."""
    coordinator: HisenseACPluginDataUpdateCoordinator = hass.data[DOMAIN][config_entry.entry_id]

    try:
        # Get devices from coordinator
        devices = coordinator.data
        if not devices:
            _LOGGER.warning("No devices found in coordinator data")
            return

        entities = []
        for device_id, device in devices.items():
            if isinstance(device, HisenseDeviceInfo):
                if device.is_wm() or device.is_dryer():
                    for time_type, time_info in TIME_TYPES.items():
                        parser = coordinator.api_client.parsers.get(device.device_id)
                        if not parser:
                            continue
                        # _LOGGER.debug("attribute = %s, parser = %s", time_info["key"], parser.attributes)
                        if device.has_attribute(time_info["key"], parser):
                            _LOGGER.debug(
                                "Adding %s time for device: %s",
                                time_info["name"],
                                device.name
                            )
                            # _LOGGER.info("当前设备: %s: %s", device.feature_code, device.status)
                            if time_info["key"] == "DelayEndTime_7s" and (device.type_code == "025" or device.type_code == "030") and device.status.get("ModelFlag") == "7S":
                                entity = HisenseTime(
                                    coordinator,
                                    device,
                                    time_type,
                                    time_info,
                                )
                                entities.append(entity)
                            elif time_info["key"] == "DelayEndTime_7s" and (device.type_code == "027" or device.type_code == "032"):
                                entity = HisenseTime(
                                    coordinator,
                                    device,
                                    time_type,
                                    time_info,
                                )
                                entities.append(entity)
                            else:
                                continue
                else:
                    _LOGGER.warning(
                        "Skipping unsupported device: %s-%s (%s)",
                        getattr(device, 'type_code', None),
                        getattr(device, 'feature_code', None),
                        getattr(device, 'name', None)
                    )

        if not entities:
            _LOGGER.warning("No supported times found")
            return

        # _LOGGER.info("Adding %d time entities", len(entities))
        async_add_entities(entities)

    except Exception as err:
        _LOGGER.error("Failed to set up time platform: %s", err)
        raise

class HisenseTime(CoordinatorEntity, TimeEntity):
    """Representation of a Hisense AC time entity."""

    _attr_has_entity_name = True
    _debounce_delay = 10

    def __init__(
        self,
        coordinator: HisenseACPluginDataUpdateCoordinator,
        device: HisenseDeviceInfo,
        time_type: str,
        time_info: dict,
    ) -> None:
        """Initialize the time entity."""
        super().__init__(coordinator)
        self._last_action_time = 0  # 上次操作时间
        self.device = device
        self.cached = False
        self.feature_code = device.feature_code
        self._time_info = time_info
        self._device_id = device.puid
        self._time_type = time_type
        self._time_key = time_info["key"]
        # 从设备状态获取当前时间值
        hour = int(device.status.get("DelayEndTime_Hour", "0"))
        minute = int(device.status.get("DelayEndTime_Minute", "0"))
        self._attr_unique_id = f"{device.device_id}_{time_type}"
        self._attr_name = time_info["name"]
        self._last_cloud_value = None  # 新增：存储最后一次云端推送的状态值
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, device.device_id)},
            name=device.name,
            manufacturer=device.brand,
            model=f"{device.type_name} ",
        )
        self._attr_icon = time_info["icon"]
        self._attr_entity_registry_enabled_default = True
        self._attr_translation_key = time_info.get("translation_key")
        # 独立的本地防跳变状态
        self._pending_state = None  # None/True/False
        self._pending_state_time = 0
        self._debounce_delay = 10#防跳变限制时间

        _LOGGER.debug("time init, %s", self._attr_device_info)

    async def async_added_to_hass(self):
        """当实体被添加到 Home Assistant 时调用。"""
        await super().async_added_to_hass()
        #订阅设备状态变化事件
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
        _LOGGER.debug("设备time状态变化事件: %s", event.data)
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
        translation_key = "DelayEndTime_time_Hour"  # 使用时间类型作为键
        current_lang = hass.config.language
        translations = hass.data.get(f"{DOMAIN}.translations", {}).get(current_lang, {})
        translated_name = translations.get(translation_key, self._time_info["name"])
        return translated_name

    @property
    def _device(self):
        """Get current device data from coordinator."""
        return self.coordinator.get_device(self._device_id)

    @property
    def available(self) -> bool:

        # _LOGGER.info("设备 %s 是否可用: %s", self.feature_code, self._device.is_onOff)  # 调用方法并获取返回值
        if not self._device or not self._device.is_online:
            return False
        if self._device.type_code == "030" or self._device.type_code == "025":
            if self._device.status.get("Child_lock") == "1" or self._device.status.get("ApplicationPermissions") not in ["3", "2"]:
                return False
            elif self._device.status.get("machine_status") == "2" or self._device.status.get("machine_status") == "3":
                return False
        elif self._device.type_code == "032":
            if self._device.status.get("Appliance_status") == "5":
                return False
        # elif self._device.type_code == "027":
        #     if self._device.status.get("Status") == "6":
        #         return False
        # if (self._device.type_code == "030" or self._device.type_code == "025") and (self._device.status.get("machine_status") == "2" or self._device.status.get("machine_status") == "3"):
        #     return False
        return True

    @property
    def native_value(self) -> str:
        if not self._device:
            return None
        # 1. 安全获取设备状态值，并转换为整数（非数字则返回0，避免报错）
        def safe_int(val):
            try:
                return int(val)
            except (ValueError, TypeError):
                return 0
        if self._device.type_code == "025" or self._device.type_code == "030":
            # 从设备状态获取值，通过safe_int安全转换为int，默认0
            delay_h = safe_int(self._device.status.get("DelayEndTime", 0) if self._device.type_code == "025" else self._device.status.get("DelayEndTime_Hour", 0))
            delay_m = safe_int(self._device.status.get("DelayEndTime_Minute", 0))
            program_total_m = safe_int(self._device.status.get("Selected_program_total_time_in_minutes", 0))
            Selected_program_remaining_time_in_minutes= safe_int(self._device.status.get("Selected_program_remaining_time_in_minutes", 0))
            # 2. 计算程序时长的时分拆分（和原逻辑一致）
            program_h = program_total_m // 60
            program_m = program_total_m % 60

            # 3. 计算延时+程序的总小时、总分钟（原逻辑的核心叠加值）
            total_add_h = delay_h + program_h
            total_add_m = delay_m + program_m
            timezone = str(self.hass.config.time_zone or "UTC")
            # 4. 定义当前时间（修复now未定义问题）
            now = datetime.now(tz=ZoneInfo(timezone))   

            if delay_h == 0 and delay_m == 0:
                now = now + timedelta(minutes=program_total_m)
                return time(hour=now.hour, minute=now.minute, second=0)
            # 情况1：总叠加时间为0 → 返回当前整分钟时间
            if total_add_h == 0 and total_add_m == 0:
                return time(hour=now.hour, minute=now.minute, second=0)

            new_h = now + timedelta(minutes=Selected_program_remaining_time_in_minutes)

            return time(hour=new_h.hour, minute=new_h.minute, second=0)
        elif self._device.type_code == "032" or self._device.type_code == "027":
            # 延迟开始剩余时间 DelayStart_DelayEnd_remaining_timein_minutes
            delay_remaining_m = safe_int(self._device.status.get("Delay_start_remaining_time_in_minutes", 0) if self._device.type_code == "027" else self._device.status.get("DelayStart_DelayEnd_remaining_timein_minutes", 0))
            # 延迟开始到结束剩余时间 DelayStart_DelayEnd_remaining_timein_minutes
            delay_end_remaining_m = safe_int(self._device.status.get("Delaystart_delayend_remaining_time_in_minutes", 0) if self._device.type_code == "027" else self._device.status.get("Delaystart_delayend_remaining_time_in_minutes", 0))
            # 程序持续时间 Selected_programduration_inminutes
            program_total_m = safe_int(self._device.status.get("Selected_program_duration_in_minutes", 0) if self._device.type_code == "027" else self._device.status.get("Selected_programduration_inminutes", 0))
            
            Delaystart_delayend_mode_status = self._device.status.get("Delaystart_delayend_mode_status",1) if self._device.type_code == "027" else self._device.status.get("DelayStart_DelayEnd_mode",2)
            
            
            timezone = str(self.hass.config.time_zone or "UTC")
            now = datetime.now(tz=ZoneInfo(timezone))
            
            total_remaining_m = 0
            if self._device.type_code == "027":
                total_remaining_m = delay_end_remaining_m if Delaystart_delayend_mode_status == "1" else delay_remaining_m + program_total_m
            else:
                total_remaining_m = delay_end_remaining_m if Delaystart_delayend_mode_status == "3" else delay_remaining_m + program_total_m
            
            # 如果有剩余时间，计算结束时间
            if total_remaining_m > 0:
                end_time = now + timedelta(minutes=total_remaining_m)
                return time(hour=end_time.hour, minute=end_time.minute, second=0)
            else:
                end_time = now + timedelta(minutes=program_total_m)
                # 没有剩余时间，返回当前时间
                return time(hour=end_time.hour, minute=end_time.minute, second=0)


    async def async_set_value(self, value: str) -> None:
        _LOGGER.debug("async set time value: %s", value)

        if not self._device:
            _LOGGER.error("Device not found for time value change")
            return
        def safe_int(val):
            try:
                return int(val)
            except (ValueError, TypeError):
                return 0

        send_hour = 0
        send_minute = 0
        send_guard_time = 0
        if self._device.type_code == "025" or self._device.type_code == "030":
            program_total_m = safe_int(self._device.status.get("Selected_program_total_time_in_minutes", 0))
            # 解析时间值为小时和分钟
            try:
                timezone = str(self.hass.config.time_zone or "UTC")
                now = datetime.now(tz=ZoneInfo(timezone))
                one_day_later = now + timedelta(days=1)  # 24小时后
                now_program_total = now + timedelta(minutes=program_total_m)
                
                # 不能选择 现在时间+程序时长 大于 24小时后的时间
                delay_h = value.hour    # 小时（24小时制，0-23）
                delay_m = value.minute  # 分钟（0-59）

                now_total_m = one_day_later.hour * 60 + one_day_later.minute

                now_program_total_m = now_program_total.hour * 60 + now_program_total.minute

                delay_total_m = delay_h * 60 + delay_m 

                if now_total_m < delay_total_m < now_program_total_m:
                        notification_data = {"title": "Error",
                                "message": "Time must be within 24 hours."}
                        await notification.async_persistent_notify(self.hass, self._device, notification_data)
                        return
                if delay_h <= now.hour and delay_m <= now.minute: #说明是明天的时间
                    select_time = one_day_later.replace(hour=delay_h, minute=delay_m)
                    time_diff = select_time - now
                    total_minutes = int(time_diff.total_seconds() // 60)
                    send_hour = total_minutes // 60
                    send_minute = total_minutes % 60
                if delay_h > now.hour or  (delay_h == now.hour and delay_m> now.minute): #说明是今天的时间
                        select_time = now.replace(hour=delay_h, minute=delay_m)
                        _LOGGER.debug("async today set: %s, %s", delay_h, delay_m)
                        time_diff = select_time - now 
                        total_minutes = int(time_diff.total_seconds() // 60)
                        send_hour = total_minutes // 60
                        send_minute = total_minutes % 60
                _LOGGER.debug("async set time send time: %s, %s", send_hour, send_minute)
            except ValueError:
                _LOGGER.error("Invalid time format %s", value)
                return
        elif self._device.type_code == "032" or self._device.type_code == "027":
            program_total_m = safe_int(self._device.status.get("Selected_program_duration_in_minutes", 0) if self._device.type_code == "027" else self._device.status.get("Selected_programduration_inminutes", 0))

            try:
                timezone = str(self.hass.config.time_zone or "UTC")
                now = datetime.now(tz=ZoneInfo(timezone))
                one_day_later = now + timedelta(days=1)  # 24小时后
                now_program_total = now + timedelta(minutes=program_total_m)
                
                # 不能选择 现在时间+程序时长 大于 24小时后的时间
                delay_h = value.hour    # 小时（24小时制，0-23）
                delay_m = value.minute  # 分钟（0-59）

                now_total_m = one_day_later.hour * 60 + one_day_later.minute

                now_program_total_m = now_program_total.hour * 60 + now_program_total.minute

                delay_total_m = delay_h * 60 + delay_m 

                if now_total_m < delay_total_m < now_program_total_m:
                        notification_data = {"title": "Error",
                                "message": "Time must be within 24 hours."}
                        await notification.async_persistent_notify(self.hass, self._device, notification_data)
                        return
                if delay_h <= now.hour and delay_m <= now.minute: #说明是明天的时间
                    select_time = one_day_later.replace(hour=delay_h, minute=delay_m)
                    time_diff = select_time - now
                    # 计算时间差（分钟）开始到结束的时间分钟数
                    send_guard_time = int(time_diff.total_seconds() // 60)
                if delay_h > now.hour or  (delay_h == now.hour and delay_m> now.minute): #说明是今天的时间
                    select_time = now.replace(hour=delay_h, minute=delay_m)
                    _LOGGER.debug("async today set: %s, %s", delay_h, delay_m)
                    time_diff = select_time - now 
                    send_guard_time = int(time_diff.total_seconds() // 60)
            except ValueError:
                _LOGGER.error("Invalid time format %s", value)
                return
        # Set the value using the coordinator
        try:
            if  self._device.type_code == "025":
                await self.coordinator.async_control_device(
                        puid=self._device_id,
                        properties=  {
                            "DelayEndTime": str(send_hour),
                            "DelayEndTime_Minute": str(send_minute)
                        }
                    )
            elif  self._device.type_code == "030":
                await self.coordinator.async_control_device(
                        puid=self._device_id,
                        properties=  {
                            "DelayEndTime_Hour": str(send_hour),
                            "DelayEndTime_Minute": str(send_minute)
                        }
                    )
            elif  self._device.type_code == "032" or self._device.type_code == "027":
                            
                Delaystart_delayend_mode_status = self._device.status.get("Delaystart_delayend_mode_status",1) if self._device.type_code == "027" else self._device.status.get("DelayStart_DelayEnd_mode",1)
            
                await self.coordinator.async_control_device(
                        puid=self._device_id,
                        properties=  {
                            "Delaystart_delayend_mode": Delaystart_delayend_mode_status,
                            "Delaystart_delayend_remaining_time_in_minutes": str(send_guard_time)
                        }
                    )
            # Update the local state immediately
            # 强制更新状态
            await self.coordinator.async_request_refresh()
        except Exception as err:
            _LOGGER.error("Failed to set time value: %s", err)
            raise
