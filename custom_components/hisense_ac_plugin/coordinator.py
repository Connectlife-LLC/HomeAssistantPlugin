"""Data update coordinator for Hisense AC Plugin."""
from __future__ import annotations

import logging
from datetime import timedelta, datetime
from typing import Any
import random

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.helpers.entity_registry import EntityRegistry, async_get as async_get_entity_registry
from homeassistant.helpers.device_registry import DeviceRegistry, async_get as async_get_device_registry

from . import notification
from .api import HisenseApiClient, DeviceInfo
from .const import DOMAIN, UPDATE_INTERVAL
from .websocket import HisenseWebSocket
import asyncio

_LOGGER = logging.getLogger(__name__)

class HisenseACPluginDataUpdateCoordinator(DataUpdateCoordinator):
    """Class to manage fetching data from the API."""

    def __init__(
        self,
        hass: HomeAssistant,
        api_client: HisenseApiClient,
        config_entry: ConfigEntry,
    ) -> None:
        """Initialize."""
        super().__init__(
            hass,
            _LOGGER,
            name="hisense_ac_plugin",
            update_interval=timedelta(seconds=UPDATE_INTERVAL),
            update_method=self._async_update_data
        )
        self.api_client = api_client
        self.config_entry = config_entry
        self._devices: dict[str, DeviceInfo] = {}
        self._websocket: HisenseWebSocket | None = None
        self._websocket_connected = False
        self._ws_message_flags = {}  # device_id: asyncio.Event
        self._is_initializing = False  # 标记是否正在初始化
        self._notification_sent = set()  # 用于存储已发送通知的设备ID
        self._phone_code = ""

    def _get_translation(self, key: str, language: str = None) -> str:
        """Get translation for a given key."""
        if language is None:
            language = self.hass.config.language or "en"

        _LOGGER.debug("Looking up translation for key: %s, language: %s", key, language)
        translations = self.hass.data.get(f"{DOMAIN}.translations", {})
        lang_translations = translations.get(language, translations.get("en", {}))

        return lang_translations.get(key, key)

    async def _check_program_completion(self) -> None:
        """Check all devices for program completion and send notifications."""
        for device_id, device in self._devices.items():
            try:
                dev_key = f"{device.type_code}_{device.device_id}"
                #_LOGGER.debug("Checking program completion for device %s", dev_key)
                if not device.is_online:
                    continue
                if device.type_code == "030":
                    machine_status = device.status.get("machine_status")
                    remaining_time = device.status.get("Selected_program_remaining_time_in_minutes")
                    if machine_status == "2" and remaining_time == "0":
                        if dev_key not in self._notification_sent:
                            notification_data = {
                                "title": self._get_translation("program_finished_title"),
                                "message": f"{device.name} {self._get_translation('program_finished_message')}"
                            }
                            await notification.async_persistent_notify(self.hass, device, notification_data)
                            self._notification_sent.add(dev_key)
                            #_LOGGER.info(f"Sent program finished notification for device {device.name}")
                
                # 032干衣机停止
                elif device.type_code == "032":
                    #appliance_status = device.status.get("Appliance_status")
                    #remaining_time = device.status.get("Selected_programremaining_time_inminutes")
                    appliance_status = device.status.get("Current_programphase")
                    if appliance_status == "11":
                        if dev_key not in self._notification_sent:
                            notification_data = {
                                "title": self._get_translation("program_finished_title"),
                                "message": f"{device.name} {self._get_translation('program_finished_message')}"
                            }
                            await notification.async_persistent_notify(self.hass, device, notification_data)
                            self._notification_sent.add(dev_key)
                            #_LOGGER.info(f"Sent program finished notification for device {device.name}")
                
                # 025洗衣机程序完成
                elif device.type_code == "025":
                    # machine_status = device.status.get("machine_status")
                    # remaining_time = device.status.get("Selected_program_remaining_time_in_minutes")
                    # if machine_status == "2" and remaining_time == "0":
                    machine_status = device.status.get("Current_program_phase")
                    if machine_status == "10":
                        #     self._notification_sent.remove(dev_key)
                        if dev_key not in self._notification_sent:
                            notification_data = {
                                "title": self._get_translation("program_finished_title"),
                                "message": f"{device.name} {self._get_translation('program_finished_message')}"
                            }
                            await notification.async_persistent_notify(self.hass, device, notification_data)
                            self._notification_sent.add(dev_key)
                            #_LOGGER.info(f"Sent program finished notification for device {device.name}")
                
                # 027洗衣机程序完成
                elif device.type_code == "027":
                    # machine_status = device.status.get("Status")
                    # remaining_time = device.status.get("Selected_program_remaining_time_in_minutes")
                    machine_status = device.status.get("Current_washing_program_phase_status")
                    if machine_status == "13":
                        if dev_key not in self._notification_sent:
                            notification_data = {
                                "title": self._get_translation("program_finished_title"),
                                "message": f"{device.name} {self._get_translation('program_finished_message')}"
                            }
                            await notification.async_persistent_notify(self.hass, device, notification_data)
                            self._notification_sent.add(dev_key)
                           
                            #_LOGGER.info(f"Sent program finished notification for device {device.name}")
                
                # 重置通知状态（当设备开始新程序时）
                if device.type_code in ["025", "027", "030", "032"]:
                    if device.type_code == "032":
                        appliance_status = device.status.get("Current_programphase")
                        if appliance_status != "11" and dev_key in self._notification_sent:
                            self._notification_sent.remove(dev_key)
                    elif device.type_code == "030":
                        machine_status = device.status.get("Current_program_phase", "0")
                        if machine_status != "5" and dev_key in self._notification_sent:
                            self._notification_sent.remove(dev_key)
                    elif device.type_code == "025":
                        machine_status = device.status.get("Current_program_phase")
                        if machine_status != "10" and dev_key in self._notification_sent:
                            self._notification_sent.remove(dev_key)
                    elif device.type_code == "027":
                        machine_status = device.status.get("Current_washing_program_phase_status")
                        if machine_status != "13" and dev_key in self._notification_sent:
                            self._notification_sent.remove(dev_key)
                            
            except Exception as error:
                _LOGGER.error(f"Error checking program completion for device {device_id}: {error}")


    async def check_cumulative_consumption(self, device: HisenseDevice) -> None:
        """Check cumulative consumption for all devices."""
        if device.status.get("Electricit_consumption_int") is not None:
            value = device.status.get("Electricit_consumption_int", "0")
            _LOGGER.debug("Electricit_consumption_int value: %s", value)
            decimalValue = device.status.get("Electricit_consumption_decimal", "0")
            decimalValue = "{:02d}".format(int(decimalValue))
            # Initialize current consumption value
            current_consumption = float(f"{value}.{decimalValue}") if device.is_online else 0.0

            # Use global storage in hass.data
            if DOMAIN not in self.hass.data:
                self.hass.data[DOMAIN] = {}
            if "cumulative_consumption" not in self.hass.data[DOMAIN]:
                self.hass.data[DOMAIN]["cumulative_consumption"] = {}
            if "last_consumption" not in self.hass.data[DOMAIN]:
                self.hass.data[DOMAIN]["last_consumption"] = {}
            if "last_online_status" not in self.hass.data[DOMAIN]:
                self.hass.data[DOMAIN]["last_online_status"] = {}
            if "program_end" not in self.hass.data[DOMAIN]:
                self.hass.data[DOMAIN]["program_end"] = set()

            # Get current cumulative value
            device_key = f"energy_{device.device_id}"

            if device_key not in self.hass.data[DOMAIN]["cumulative_consumption"]:
                self.hass.data[DOMAIN]["cumulative_consumption"][device_key] = 0.0
            
            cumulative_consumption = self.hass.data[DOMAIN]["cumulative_consumption"][device_key]

            if device_key in self.hass.data[DOMAIN]["last_consumption"]:
                last_consumption = self.hass.data[DOMAIN]["last_consumption"][device_key]
                cumulative_consumption += current_consumption
                # if current_consumption < last_consumption:
                #     # Device counter has reset, add the full current value
                #     cumulative_consumption += current_consumption
                # if current_consumption > last_consumption:
                #     # Normal increment, add the difference
                #     cumulative_consumption += (current_consumption - last_consumption)
                # elif current_consumption == last_consumption:
                #     # No change, do nothing
                #     cumulative_consumption += 0.0
                # Do nothing when current_consumption == last_consumption to avoid duplicate additions
            else:
                # First reading, set initial cumulative value
                cumulative_consumption = current_consumption

            # Update stored values
            self.hass.data[DOMAIN]["cumulative_consumption"][device_key] = cumulative_consumption
            self.hass.data[DOMAIN]["last_consumption"][device_key] = current_consumption

            device.status["cumulative_consumption"] = cumulative_consumption
            #_LOGGER.debug("累计能耗计算: 上次操作时间=%s", self._last_action_time)

            _LOGGER.debug("累计能耗计算: 当前值=%s, 累计值=%s", current_consumption, cumulative_consumption)
            # Return cumulative consumption instead of current value
    async def async_setup(self) -> bool:
        """Set up the coordinator."""
        try:
            # 标记正在初始化
            self._is_initializing = True
            
            # Get initial device list
            # devices = await self.api_client.async_get_devices
            # #_LOGGER.debug("coordinator:async_step:got devices:%s", devices)
            # if not devices:
            #     _LOGGER.error("No devices found during setup")
            #     self._is_initializing = False
            #     return False
            # Update initial device statuses
            devices = await self._async_update_data()
            
            #_LOGGER.debug("Initial device list: %s", devices)
            # self._devices = devices
            # self.data = devices  # Set initial data
            
            # Set up WebSocket connection
            self._websocket = HisenseWebSocket(
                self.hass,
                self.api_client,
                self._handle_ws_message
            )
            await self._websocket.async_connect()
            self._websocket_connected = True
            self._phone_code = self._websocket.phone_code

            _LOGGER.info("WebSocket connection established")
            
            # 初始化完成
            self._is_initializing = False
            
            return True
        except Exception as error:
            _LOGGER.error("Error setting up coordinator: %s", error)
            self._is_initializing = False
            return False

    async def _async_update_data(self):
        """Update data via library."""
        try:
            _LOGGER.info("Starting periodic update for all devices at %s", datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
            
            # Get all device statuses in one call
            devices = await self.api_client.async_get_devices
            #_LOGGER.debug("coordinator:_async_update_data:got devices:%s", devices)
            if not devices:
                _LOGGER.warning("No devices found during update")
                # 清空本地设备列表
                self._devices = {}
                self.data = {}
                self.async_set_updated_data(self._devices)
                return self._devices
            
            # 2.1 获取设备注册表
            device_reg = async_get_device_registry(self.hass)
            # entity_reg = async_get_entity_registry(self.hass)

            # all_entities = list(entity_reg.entities.values())

            # 2.2 查找当前集成的设备
            all_devices = list(device_reg.devices.values())
            current_integration_devices = []
                # 3. 打印设备关键信息（示例）
            # for entity in all_entities:
            #     _LOGGER.info(f"实体ID: {entity.id}")
            #     _LOGGER.info(f"实体ID: {entity.entity_id}")
            #     _LOGGER.info(f"实体名称: {entity.name}")
            #     _LOGGER.info(f"所属设备ID: {entity.device_id}")
            #     _LOGGER.info("-" * 50)
            for device in all_devices:
                # _LOGGER.info(f"设备ID: {device.id}")
                # _LOGGER.info(f"设备名称: {device.name_by_user or device.name}")
                # _LOGGER.info(f"设备唯一标识: {device.identifiers}")
                # _LOGGER.info(f"所属集成: {device.config_entries}")
                # _LOGGER.info("-" * 50)
                # 遍历设备的唯一标识，匹配当前 DOMAIN
                for (device_domain, _) in device.identifiers:
                    if device_domain == DOMAIN:
                        current_integration_devices.append(device)
                        break  # 避免同一设备被重复添加

            # 3. 对比远程设备和本地设备
            remote_device_ids = set(devices.keys())
            devices_to_remove_ids = set()
            _LOGGER.info(f"remote_device_ids: {remote_device_ids}")
            
            # 收集本地设备的标识符
            local_device_ids = set()
            for device in current_integration_devices:
                for identifier in device.identifiers:
                    if identifier[0] == DOMAIN:
                        local_device_ids.add(identifier[1])
                        if identifier[1] not in remote_device_ids:
                            devices_to_remove_ids.add(device.id)
            
            # 4. 处理新设备
            new_devices_added = False
            for device_id, device in devices.items():
                if device_id not in local_device_ids:
                    # 创建新设备
                    device_reg.async_get_or_create(
                        config_entry_id=self.config_entry.entry_id,
                        identifiers={(DOMAIN, device_id)},
                        name=device.name,
                        manufacturer=device.brand,
                        model=f"{device.type_name}",
                    )
                    _LOGGER.info(f"Added new device: {device.name} (ID: {device_id})")
                    new_devices_added = True
            
            # 6. 移除不存在的设备
            if devices_to_remove_ids:
                _LOGGER.info(f"Devices to remove: {devices_to_remove_ids}")
                for device_id in devices_to_remove_ids:
                    # 移除关联实体
                    # for entity in all_entities:
                    #     if entity.device_id == device_id:
                    #         entity_reg.async_remove(entity.entity_id)
                    #         _LOGGER.info(f"Removed entity: {entity.id} (belonging to removed device: {device_id})")
                    device_reg.async_remove_device(device_id)
                    _LOGGER.info("-" * 50)


            # Update coordinator data
            self._devices = devices
            self.data = devices
            #_LOGGER.info("Successfully updated %d devices", len(devices))
            
            self.async_set_updated_data(self._devices)


            # 8. 检查程序完成状态并发送通知
            await self._check_program_completion()
            
            # 7. 如果有新设备添加，重新加载配置项以创建实体
            if new_devices_added and not self._is_initializing:
                _LOGGER.info("New devices added, reloading config entry to create entities")
                # 使用 create_task 避免阻塞当前更新过程
                self.hass.create_task(self.hass.config_entries.async_reload(self.config_entry.entry_id))
            
            return self._devices
            
        except Exception as error:
            _LOGGER.error("Error updating device data: %s", error)
            raise UpdateFailed(f"Error communicating with API: {error}")

    # async def async_refresh_device(self, device_id: str) -> None:
    #     """Manually refresh a specific device's status."""
    #     try:
    #         if device_id not in self._devices:
    #             _LOGGER.warning("Device %s not found", device_id)
    #             self._devices = self._devices - {device_id}
    #             self.async_set_updated_data(self._devices)
    #             return

    #         _LOGGER.debug("Manually refreshing device %s", device_id)
            
    #         # Get all device statuses in one call since it's more efficient
    #         devices = await self.api_client.async_get_devices
    #         #_LOGGER.debug("coordinator:async_refresh_deivce:got devices:%s", devices)
    #         if devices and device_id in devices:
    #             self._devices = devices
    #             self.data = devices
    #             self.async_set_updated_data(self._devices)
    #             _LOGGER.info("Manually refreshed device %s", device_id)
    #         else:
    #             _LOGGER.warning("Device %s not found in update response", device_id)
                
    #     except Exception as error:
    #         _LOGGER.error("Error refreshing device %s: %s", device_id, error)

    # async def async_refresh_all_devices(self) -> None:
    #     """Manually refresh all devices' status."""
    #     try:
    #         _LOGGER.debug("Manually refreshing all devices")
    #         devices = await self.api_client.async_get_devices
    #         #_LOGGER.debug("coordinator:async_refresh_all_devices:got devices:%s", devices)
    #         if devices:
    #             self._devices = devices
    #             self.data = devices
    #             self.async_set_updated_data(self._devices)
    #             #_LOGGER.info("Successfully refreshed %d devices", len(devices))
    #         else:
    #             _LOGGER.warning("No devices found during refresh")
                
    #     except Exception as error:
    #         _LOGGER.error("Error refreshing devices: %s", error)

    async def async_control_device(self, puid: str, properties: dict[str, Any], timeout: float = 5.0) -> None:
        """Control a device, WebSocket优先，推送超时兜底拉取。"""
        _LOGGER.info("Controlling device %s with properties %s", puid, properties)
        # 1. 清除旧标志，创建新事件
        self._ws_message_flags[puid] = asyncio.Event()
        # 2. 下发指令
        await self.api_client.async_control_device(puid, properties)
        # 3. WebSocket 断线则直接拉取
        if not getattr(self, '_websocket_connected', True):
            await self.async_request_refresh()
            return
        # 4. 等待推送
        try:
            await asyncio.wait_for(self._ws_message_flags[puid].wait(), timeout)
        except asyncio.TimeoutError:
            await self.async_request_refresh()
        finally:
            self._ws_message_flags.pop(puid, None)

    async def async_control_device_cmd(self, puid: str, properties: dict[str, Any], timeout: float = 5.0) -> None:
        """Control a device, WebSocket优先，推送超时兜底拉取。"""
        _LOGGER.info("Controlling device %s with properties %s, phone_code %s", puid, properties, self._phone_code)
        # 1. 清除旧标志，创建新事件
        self._ws_message_flags[puid] = asyncio.Event()
        # 2. 下发指令
        await self.api_client.async_control_device_cmd(puid, properties, self._phone_code)
        # 3. WebSocket 断线则直接拉取
        if not getattr(self, '_websocket_connected', True):
            await self.async_request_refresh()
            return
        # 4. 等待推送
        try:
            await asyncio.wait_for(self._ws_message_flags[puid].wait(), timeout)
        except asyncio.TimeoutError:
            await self.async_request_refresh()
        finally:
            self._ws_message_flags.pop(puid, None)
    def get_device(self, device_id: str) -> DeviceInfo | None:
        """Get device by ID or puid."""
        # 首先尝试直接通过device_id查找
        # _LOGGER.debug("Trying to find device with ID: %s", device_id)
        # _LOGGER.debug("Available devices: %s", [f"{d.device_id} (puid: {d.puid}, type: {d.type_code}-{d.feature_code})" for d in self._devices.values()])
        
        device = self._devices.get(device_id)
        if device:
            #_LOGGER.debug("Found device by device_id: %s", device_id)
            return device
            
        # 如果找不到，尝试通过puid查找
        #_LOGGER.debug("Device not found by device_id, trying puid")
        for dev in self._devices.values():
            if getattr(dev, 'puid', None) == device_id:
                #_LOGGER.debug("Found device by puid: %s", device_id)
                return dev
        
        _LOGGER.warning("Device not found with ID or puid: %s", device_id)        
        return None

    async def async_unload(self) -> None:
        """Unload the coordinator."""
        if self._websocket and self._websocket_connected:
            await self._websocket.async_disconnect()
            self._websocket = None
            self._websocket_connected = False
            _LOGGER.debug("WebSocket connection closed")
            
        await self.api_client.async_cleanup()
        _LOGGER.debug("Coordinator unloaded")

    @callback
    async def _handle_ws_message(self, message: dict[str, Any]) -> None:
        """Handle websocket message."""
        import json
        import base64
   
        _LOGGER.debug("Starting to handle websocket message: %s", message)
        try:
            msg_type = message.get("msgTypeCode")
            _LOGGER.debug("Message type: %s", msg_type) 
            # bind_admin_unbind 绑定和解绑事件，
            if msg_type == "bind_admin_unbind" or msg_type == "bind_admin_bind":
                await self._async_update_data()
                return
            if msg_type not in ["status_wifistatus", "status_devicestatus"]:
                return

            # Parse content field which is a JSON string
            content = message.get("content", "{}")
            if not isinstance(content, str):
                _LOGGER.warning("Content is not a string: %s", type(content))
                return

            try:
                content_data = json.loads(content)
                _LOGGER.debug("Parsed message content: %s", content_data)
                

                device_id = content_data.get("puid")
                
                # _LOGGER.debug("Processing message for device: %s", device_id)
                # _LOGGER.debug("Available devices: %s", [f"{d.device_id} (puid: {d.puid}, type: {d.type_code}-{d.feature_code})" for d in self._devices.values()])
                
                # Find device by puid instead of direct dictionary lookup
                device = None
                device_key = None
                for key, dev in self._devices.items():
                    if dev.puid == device_id:
                        device = dev
                        device_key = key
                        _LOGGER.debug("Found device with puid %s, device_id: %s", device_id, key)
                        break
                
                if device and device_key:
                    #_LOGGER.debug("Found device %s in devices list", device.name)
                    device_data = device.to_dict()

                    # device_data["Electricit_consumption_int"] = "0"
                    # device_data["Electricit_consumption_decimal"] = "0"
                    # device_data["Water_consumption_int"] = "0"
                    # device_data["Water_consumption_decimal"] = "0"
                    #_LOGGER.debug("Current device data: %s", device_data)
                    
                    # Update device data based on message type
                    if msg_type == "status_wifistatus":
                        # Update online status
                        online_status = content_data.get("onlinestats")
                        if online_status is not None:
                            device_data["offlineState"] = 0 if int(online_status) == 1 else 1
                            # if device.type_code == "030" or device.type_code == "025":
                            #     device_data["Electricit_consumption_int"] = "0"
                            #     device_data["Electricit_consumption_decimal"] = "0"
                            #     device_data["Water_consumption_int"] = "0"
                            #     device_data["Water_consumption_decimal"] = "0"
                            _LOGGER.debug(
                                "Updated device %s online status: %s",
                                device_id,
                                "online" if online_status == 1 else "offline"
                            )
                    else:  # status_devicestatus
                        # Update device status attributes
                        status = content_data.get("status")
                        properties = content_data.get("properties", {})

                        # device before status
                        b_status = ""
                        if device.type_code == "030":
                            b_status = device_data["statusList"]["machine_status"]
                        elif device.type_code == "032":
                            b_status = device_data["statusList"]["Appliance_status"]
                        elif device.type_code == "025":
                            b_status = device_data["statusList"]["machine_status"]
                        elif device.type_code == "032":
                            b_status = device_data["statusList"]["Status"]
                        # Handle base64 encoded status if present
                        if status and isinstance(status, str):
                            try:
                                decoded_status = base64.b64decode(status).decode('utf-8')
                                status_json = json.loads(decoded_status)
                                #_LOGGER.debug("Decoded status: %s", status_json)
                                if status_json and isinstance(status_json, dict):
                                    # Update device status with decoded values
                                    for key, value in status_json.items():
                                        if key == "Electricit_consumption_int":
                                            _LOGGER.debug("status Electricit_consumption_int: %s", value)
                                        device_data["statusList"][key] = value
                            except Exception as e:
                                _LOGGER.warning("Failed to decode status: %s", e)
                        
                        # Update with properties if available
                        if properties and isinstance(properties, dict):
                            for key, value in properties.items():
                                if key == "error_code":
                                    _LOGGER.info("device %s error_code: %s", device.name, value)
                                # # 重置通知状态（当设备开始新程序时）
                                # if key == "machine_status" and (value == "1" or value == "0"):
                                #     dev_key = f"{device.type_code}_{device.device_id}"
                                #     if dev_key in self._notification_sent:
                                #         self._notification_sent.remove(dev_key)
                                #         _LOGGER.info(f"Reset notification status for device {device.name}")
                                device_data["statusList"][key] = value
                    # if device.device_id == "1wj120496v0w0000000ztxs":
                    #     _LOGGER.info("5iUpdated: %s", properties)
                    # if device.type_code == "030" or device.type_code == "025":
                    #     device_data["statusList"]["Electricit_consumption_int"] = 5
                    #     device_data["statusList"]["Water_consumption_int"] = 5
                    # Update device in coordinator
                    updated_device = DeviceInfo(device_data)
                    self._devices[device_key] = updated_device
                    self.data = self._devices
                    
                    # Get device type and parse status using appropriate parser
                    # device_type = updated_device.get_device_type()
                    # if device_type:
                    #     try:
                    #         from .devices import get_device_parser
                    #         parser = get_device_parser(device_type.type_code, device_type.feature_code)
                    #         _LOGGER.debug("Using parser for device type %s-%s", device_type.type_code, device_type.feature_code)
                            
                    #         # No need to parse status here, it will be parsed when accessed by climate entity
                    #         _LOGGER.debug("Device status updated: %s", updated_device.status)
                    #     except Exception as err:
                    #         _LOGGER.error("Failed to get device parser: %s", err)
                    
                    # Notify listeners of the update
                    self.hass.loop.call_soon_threadsafe(
                        self.async_set_updated_data,
                        self._devices
                    )
                    _LOGGER.info("Device %s updated via WebSocket", device_id)
                    # WebSocket推送到达，设置事件
                    if device_id in self._ws_message_flags:
                        self._ws_message_flags[device_id].set()
                else:
                    _LOGGER.debug("Device with puid %s not found in devices list", device_id)
                
            except json.JSONDecodeError as e:
                _LOGGER.warning("Failed to parse message content: %s", e)
                
        except Exception as error:
            _LOGGER.error("Error handling websocket message: %s", error, exc_info=True)
