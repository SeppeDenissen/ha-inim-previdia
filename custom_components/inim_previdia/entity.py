from __future__ import annotations

import re
from collections.abc import Sequence

from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import PrevidiaCoordinator, PrevidiaEntry

CENTRALE = "centrale"


class PrevidiaEntity(CoordinatorEntity[PrevidiaCoordinator]):
    _attr_has_entity_name = True
    gekozen = True  # False: only enabled because it is reporting something now

    def __init__(
        self, coordinator: PrevidiaCoordinator, key: str, apparaat: str = CENTRALE
    ) -> None:
        super().__init__(coordinator)
        entry = coordinator.config_entry
        soort, nummer = re.fullmatch(r"(\D+)(\d*)", apparaat).groups()
        self._attr_translation_key = key
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, f"{entry.entry_id}_{apparaat}")},
            translation_key=f"{soort}_nummer" if nummer else soort,
            translation_placeholders={"naam": entry.title, "nummer": nummer},
            manufacturer="Inim",
            model=coordinator.installatie.model.naam,
        )


def voeg_toe(
    hass: HomeAssistant,
    entry: PrevidiaEntry,
    platform: Platform,
    entiteiten: Sequence[PrevidiaEntity],
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    register = er.async_get(hass)
    bestaat = {e.unique_id: e for e in entiteiten}
    for item in er.async_entries_for_config_entry(register, entry.entry_id):
        if item.domain != platform:
            continue
        if (entiteit := bestaat.get(item.unique_id)) is None:
            register.async_remove(item.entity_id)
        elif (
            entiteit.entity_registry_enabled_default
            and entiteit.gekozen
            and item.disabled_by is er.RegistryEntryDisabler.INTEGRATION
        ):
            # Selected later: enable, unless the user disabled it
            register.async_update_entity(item.entity_id, disabled_by=None)
    async_add_entities(entiteiten)
