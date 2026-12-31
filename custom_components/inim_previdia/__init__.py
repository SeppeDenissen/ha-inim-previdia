"""Inim Previdia integration."""

from __future__ import annotations

from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er

from .coordinator import PrevidiaCoordinator, PrevidiaEntry

PLATFORMS = [Platform.BINARY_SENSOR, Platform.SENSOR]


async def async_setup_entry(hass: HomeAssistant, entry: PrevidiaEntry) -> bool:
    coordinator = PrevidiaCoordinator(hass, entry)
    entry.async_on_unload(coordinator.lezer.sluit)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    _ruim_lege_apparaten_op(hass, entry)
    return True


def _ruim_lege_apparaten_op(hass: HomeAssistant, entry: PrevidiaEntry) -> None:
    apparaten, entiteiten = dr.async_get(hass), er.async_get(hass)
    for apparaat in dr.async_entries_for_config_entry(apparaten, entry.entry_id):
        if not er.async_entries_for_device(
            entiteiten, apparaat.id, include_disabled_entities=True
        ):
            apparaten.async_update_device(
                apparaat.id, remove_config_entry_id=entry.entry_id
            )


async def async_unload_entry(hass: HomeAssistant, entry: PrevidiaEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
