"""Button platform."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from homeassistant.components.button import ButtonEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.device_registry import CONNECTION_BLUETOOTH, DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback

_LOGGER = logging.getLogger(__name__)

if TYPE_CHECKING:
    from . import SolixBLEConfigEntry


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: SolixBLEConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the buttons."""

    device = config_entry.runtime_data
    buttons: list[ButtonEntity] = []

    # Devices that accept a mid-session clock sync get a manual button.
    if getattr(device, "SUPPORTS_CLOCK_SYNC", False):
        buttons.append(SolixSyncClockButton(device))

    async_add_entities(buttons)


class SolixSyncClockButton(ButtonEntity):
    """Button that sends the current time to the device clock."""

    _attr_has_entity_name = True
    _attr_name = "Sync clock"
    _attr_icon = "mdi:clock-check-outline"
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, device) -> None:
        """Initialize the sync clock button.

        :param device: The device API object.
        """
        self._device = device
        self._attr_unique_id = f"{device.address}_sync_clock"
        self._attr_device_info = DeviceInfo(
            name=device.name,
            connections={(CONNECTION_BLUETOOTH, device.address)},
        )

    @property
    def available(self) -> bool:
        """Return if the device is available."""
        return self._device.available

    async def async_press(self) -> None:
        """Send the current time and timezone to the device."""
        try:
            await self._device.sync_clock()
        except ConnectionError as error:
            raise HomeAssistantError(
                "The device is not connected, unable to sync the clock"
            ) from error
