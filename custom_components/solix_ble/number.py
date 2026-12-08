"""Number platform."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.const import PERCENTAGE
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import CONNECTION_BLUETOOTH, DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity
from SolixBLE import MagGo3in1

_LOGGER = logging.getLogger(__name__)

if TYPE_CHECKING:
    from . import SolixBLEConfigEntry


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: SolixBLEConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the numbers."""

    device = config_entry.runtime_data
    numbers: list[NumberEntity] = []

    # Support for controlling the screen brightness of the MagGo 3-in-1.
    if isinstance(device, MagGo3in1):
        numbers.append(SolixScreenBrightnessNumber(device))

    async_add_entities(numbers)


class SolixScreenBrightnessNumber(NumberEntity, RestoreEntity):
    """Representation of a screen brightness number."""

    _attr_has_entity_name = True
    _attr_name = "Screen brightness"
    _attr_native_min_value = 0
    _attr_native_max_value = 100
    _attr_native_step = 1
    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_mode = NumberMode.SLIDER

    def __init__(self, device: MagGo3in1) -> None:
        """Initialize the screen brightness number.

        :param device: The device API object.
        """
        self._device = device
        self._attr_native_value: float | None = None
        self._attr_unique_id = f"{device.address}_screen_brightness"
        self._attr_device_info = DeviceInfo(
            name=device.name,
            connections={(CONNECTION_BLUETOOTH, device.address)},
        )
        self._update_updatable_attributes()

    async def async_added_to_hass(self) -> None:
        """Run when this Entity has been added to HA."""
        await super().async_added_to_hass()

        # The device does not report the brightness, so restore the last value
        # Home Assistant set before the restart.
        if (last_state := await self.async_get_last_state()) is not None:
            try:
                brightness = float(last_state.state)
            except ValueError:
                pass
            else:
                if (
                    self._attr_native_min_value
                    <= brightness
                    <= self._attr_native_max_value
                ):
                    self._attr_native_value = brightness

        self._device.add_callback(self._state_change_callback)

    async def async_will_remove_from_hass(self) -> None:
        """Run when entity will be removed from HA."""
        self._device.remove_callback(self._state_change_callback)

    def _update_updatable_attributes(self) -> None:
        """Update this entities updatable attrs from the devices state."""
        self._attr_available = self._device.available

    def _state_change_callback(self) -> None:
        """Run when device informs of state update. Updates local properties."""
        _LOGGER.debug("Received state notification from device %s", self.name)
        self._update_updatable_attributes()
        self.async_write_ha_state()

    async def async_set_native_value(self, value: float) -> None:
        """Change the screen brightness.

        The charger acknowledges the command but does not report the
        brightness back, so the entity tracks the last value set.

        :param value: The brightness percentage to set.
        """
        brightness = int(value)
        await self._device.set_screen_brightness(brightness)
        self._attr_native_value = brightness
        self.async_write_ha_state()
