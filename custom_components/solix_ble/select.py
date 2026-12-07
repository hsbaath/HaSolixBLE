"""Select platform."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from homeassistant.components.select import SelectEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import CONNECTION_BLUETOOTH, DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from SolixBLE import MagGo3in1, WorkMode

_LOGGER = logging.getLogger(__name__)

if TYPE_CHECKING:
    from . import SolixBLEConfigEntry

#: Option names shown in Home Assistant mapped to the device's work modes.
WORK_MODES: dict[str, WorkMode] = {
    "Boost": WorkMode.BOOST,
    "Ice": WorkMode.ICE,
    "Sleep": WorkMode.SLEEP,
}


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: SolixBLEConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the selects."""

    device = config_entry.runtime_data
    selects: list[SelectEntity] = []

    # Support for controlling the work mode of the MagGo 3-in-1.
    if isinstance(device, MagGo3in1):
        selects.append(
            SolixWorkModeSelect(
                device,
            ),
        )

    async_add_entities(selects)


class SolixWorkModeSelect(SelectEntity):
    """Representation of a work mode selector."""

    _attr_has_entity_name = True
    _attr_name = "Work mode"

    def __init__(self, device: MagGo3in1) -> None:
        """Initialize the device object. Does not connect.

        :param device: The device API object.
        """
        self._device = device
        self._attr_options = list(WORK_MODES)
        self._attr_current_option: str | None = None
        self._attr_unique_id = f"{device.address}_work_mode"
        self._attr_device_info = DeviceInfo(
            name=device.name,
            connections={(CONNECTION_BLUETOOTH, device.address)},
        )
        self._update_updatable_attributes()

    async def async_added_to_hass(self) -> None:
        """Run when this Entity has been added to HA."""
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

    async def async_select_option(self, option: str) -> None:
        """Change the work mode.

        The charger acknowledges the command but does not report the mode
        back, so the entity tracks the last value selected.

        :param option: The work mode to select.
        """
        await self._device.set_work_mode(WORK_MODES[option])
        self._attr_current_option = option
        self.async_write_ha_state()
