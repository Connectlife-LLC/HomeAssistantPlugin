"""Parser for Dishwasher 015 device type."""
import logging
from typing import Dict

from .base import BaseDeviceParser, DeviceAttribute
_LOGGER = logging.getLogger(__name__)

class DishWasherParser(BaseDeviceParser):
    """Parser for Dishwasher 015 device type."""

    @property
    def device_type(self) -> str:
        return "015"

    @property
    def feature_code(self) -> str:
        return "dishwasher"

    @property
    def attributes(self) -> Dict[str, DeviceAttribute]:
        if not hasattr(self, '_attributes'):
            self._attributes = {
                "Actions": DeviceAttribute(
                    key="Actions",
                    name="程序",
                    attr_type="Enum",
                    step=1,
                    value_range="0,1,2,3,4",
                    value_map={
                        "0": "持续",
                        "1": "正常",
                        "2": "自动",
                        "3": "干衣",
                        "4": "aaa",
                    },
                    read_write="RW"
                ),

            }
        return self._attributes

    def remove_attribute(self, key: str) -> None:
        """移除指定的属性"""
        if key in self.attributes:
            del self.attributes[key]