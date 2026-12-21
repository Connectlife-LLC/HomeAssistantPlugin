
import uuid
import logging
from homeassistant.core import HomeAssistant
from .models import DeviceInfo

_LOGGER = logging.getLogger(__name__)


# 左侧通知栏持久通知，需手动关闭
async def async_persistent_notify(hass: HomeAssistant, device:DeviceInfo, notification_data: dict):
    title = notification_data.get("title", "内置脚本通知")
    message = notification_data.get("message", "这是HA内置Python脚本发送的持久通知")
    noti_id = f"persistent_notification_{device.device_id}_{uuid.uuid4().hex[:8]}"

    _LOGGER.debug(f"persistent_notify: title={title}, message={message}, noti_id={noti_id}")

    try:
        # 调用HA内置服务发送持久通知
        await hass.services.async_call(
            "persistent_notification",  # 服务域
            "create",  # 服务名
            {
                "title": title,
                "message": message,
                "notification_id": noti_id
            },
        )
    except Exception as e:
        _LOGGER.error(f"持久通知失败：{e}")



