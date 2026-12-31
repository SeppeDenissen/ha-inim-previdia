from __future__ import annotations

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.const import EntityCategory, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import PrevidiaCoordinator, PrevidiaEntry
from .entity import PrevidiaEntity, voeg_toe
from .registers import Bit

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: PrevidiaEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    voeg_toe(
        hass,
        entry,
        Platform.BINARY_SENSOR,
        [
            PrevidiaVerbinding(coordinator),
            *(PrevidiaBit(coordinator, bit) for bit in coordinator.installatie.bits),
        ],
        async_add_entities,
    )


class PrevidiaBit(PrevidiaEntity, BinarySensorEntity):
    def __init__(self, coordinator: PrevidiaCoordinator, bit: Bit) -> None:
        super().__init__(coordinator, bit.key, bit.apparaat)
        self._attr_translation_key = bit.vertaling or bit.key
        if bit.nummer:
            self._attr_translation_placeholders = {"nummer": bit.nummer}
        self._bit = bit
        if bit.klasse:
            self._attr_device_class = BinarySensorDeviceClass(bit.klasse)
        if bit.diagnose:
            self._attr_entity_category = EntityCategory.DIAGNOSTIC
        self._attr_entity_registry_enabled_default = bit.standaard

    @property
    def available(self) -> bool:
        return super().available and self._bit.register in self.coordinator.data

    @property
    def is_on(self) -> bool | None:
        waarde = self.coordinator.data.get(self._bit.register)
        return None if waarde is None else bool(waarde >> self._bit.bit & 1)


class PrevidiaVerbinding(PrevidiaEntity, BinarySensorEntity):
    """Stays available so a lost connection is visible."""

    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator: PrevidiaCoordinator) -> None:
        super().__init__(coordinator, "verbinding")

    @property
    def available(self) -> bool:
        return True

    @property
    def is_on(self) -> bool:
        return self.coordinator.last_update_success
