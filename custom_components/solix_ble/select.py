"""Select platform."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from homeassistant.components.select import SelectEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import CONNECTION_BLUETOOTH, DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity
from SolixBLE import ClockFormat, DisplayTimeout, MagGo3in1, SolixBLEDevice, WorkMode

_LOGGER = logging.getLogger(__name__)

if TYPE_CHECKING:
    from . import SolixBLEConfigEntry

#: Option names shown in Home Assistant mapped to the device's work modes.
WORK_MODES: dict[str, WorkMode] = {
    "Boost": WorkMode.BOOST,
    "Ice": WorkMode.ICE,
    "Sleep": WorkMode.SLEEP,
}

#: Option names shown in Home Assistant mapped to the device's screen timeouts.
SCREEN_TIMEOUTS: dict[str, DisplayTimeout] = {
    "30 s": DisplayTimeout.S30,
    "1 min": DisplayTimeout.S60,
    "5 min": DisplayTimeout.S300,
    "30 min": DisplayTimeout.S1800,
}

#: Option names shown in Home Assistant mapped to the device's clock formats.
CLOCK_FORMATS: dict[str, ClockFormat] = {
    "12-hour": ClockFormat.TWELVE_HOUR,
    "24-hour": ClockFormat.TWENTY_FOUR_HOUR,
}

#: Option names shown in Home Assistant mapped to the device's clock themes.
CLOCK_THEMES: dict[str, int] = {
    "Theme 1": 1,
    "Theme 2": 2,
    "Theme 3": 3,
}


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: SolixBLEConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the selects."""

    device = config_entry.runtime_data
    selects: list[SelectEntity] = []

    # Support for controlling the settings of the MagGo 3-in-1.
    if isinstance(device, MagGo3in1):
        selects.extend([
            SolixWorkModeSelect(device),
            SolixScreenTimeoutSelect(device),
            SolixClockFormatSelect(device),
            SolixClockThemeSelect(device),
        ])

    async_add_entities(selects)


class SolixSelectEntity(SelectEntity, RestoreEntity):
    """Representation of a select."""

    _attr_has_entity_name = True

    def __init__(
        self,
        device: SolixBLEDevice,
        name: str,
        attribute: str,
        options: list[str],
    ) -> None:
        """Initialize the device object. Does not connect.

        :param device: The device API object.
        :param name: Name of the select entity.
        :param attribute: Attribute used in unique ID generation.
        :param options: Options available to the select.
        """
        self._device = device
        self._attr_name = name
        self._attr_options = options
        self._attr_current_option: str | None = None
        self._attr_unique_id = f"{device.address}_{attribute}"
        self._attr_device_info = DeviceInfo(
            name=device.name,
            connections={(CONNECTION_BLUETOOTH, device.address)},
        )
        self._update_updatable_attributes()

    async def async_added_to_hass(self) -> None:
        """Run when this Entity has been added to HA."""
        await super().async_added_to_hass()

        # The device does not report these settings, so restore the last value
        # Home Assistant set before the restart.
        if (last_state := await self.async_get_last_state()) is not None:
            if last_state.state in self._attr_options:
                self._attr_current_option = last_state.state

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


class SolixWorkModeSelect(SolixSelectEntity):
    """Representation of a work mode selector."""

    def __init__(self, device: MagGo3in1) -> None:
        """Initialize the work mode selector.

        :param device: The device API object.
        """
        super().__init__(device, "Work mode", "work_mode", list(WORK_MODES))

    async def async_select_option(self, option: str) -> None:
        """Change the work mode.

        The charger acknowledges the command but does not report the mode
        back, so the entity tracks the last value selected.

        :param option: The work mode to select.
        """
        await self._device.set_work_mode(WORK_MODES[option])
        self._attr_current_option = option
        self.async_write_ha_state()


class SolixScreenTimeoutSelect(SolixSelectEntity):
    """Representation of a screen timeout selector."""

    def __init__(self, device: MagGo3in1) -> None:
        """Initialize the screen timeout selector.

        :param device: The device API object.
        """
        super().__init__(device, "Screen timeout", "screen_timeout", list(SCREEN_TIMEOUTS))

    async def async_select_option(self, option: str) -> None:
        """Change the screen timeout.

        The charger acknowledges the command but does not report the timeout
        back, so the entity tracks the last value selected.

        :param option: The screen timeout to select.
        """
        await self._device.set_screen_timeout(SCREEN_TIMEOUTS[option])
        self._attr_current_option = option
        self.async_write_ha_state()


class SolixClockFormatSelect(SolixSelectEntity):
    """Representation of a clock format selector."""

    def __init__(self, device: MagGo3in1) -> None:
        """Initialize the clock format selector.

        :param device: The device API object.
        """
        super().__init__(device, "Clock format", "clock_format", list(CLOCK_FORMATS))

    async def async_select_option(self, option: str) -> None:
        """Change the clock format.

        The charger acknowledges the command but does not report the format
        back, so the entity tracks the last value selected.

        :param option: The clock format to select.
        """
        await self._device.set_clock_format(CLOCK_FORMATS[option])
        self._attr_current_option = option
        self.async_write_ha_state()


class SolixClockThemeSelect(SolixSelectEntity):
    """Representation of a clock theme selector."""

    def __init__(self, device: MagGo3in1) -> None:
        """Initialize the clock theme selector.

        :param device: The device API object.
        """
        super().__init__(device, "Clock theme", "clock_theme", list(CLOCK_THEMES))

    async def async_select_option(self, option: str) -> None:
        """Change the clock theme.

        The charger acknowledges the command but does not report the theme
        back, so the entity tracks the last value selected.

        :param option: The clock theme to select.
        """
        await self._device.set_clock_theme(CLOCK_THEMES[option])
        self._attr_current_option = option
        self.async_write_ha_state()
