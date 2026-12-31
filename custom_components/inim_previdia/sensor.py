from __future__ import annotations

from collections.abc import Callable
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.const import EntityCategory, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import CONF_GROEPEN, CONF_ZONES
from .coordinator import PrevidiaCoordinator, PrevidiaEntry
from .entity import PrevidiaEntity, voeg_toe
from .registers import (
    GROEP,
    KIEZER,
    NORMAAL,
    TIMERS,
    Soort,
    actieve_timers,
    lees_nummers,
    timer_toestand,
)

PARALLEL_UPDATES = 0

type Data = dict[int, int]


def _tellers(coordinator: PrevidiaCoordinator) -> list[PrevidiaTeller]:
    """Count all zones and detectors, including those without an entity."""
    inst = coordinator.installatie
    engels = not coordinator.hass.config.language.startswith("nl")
    groepen: dict[str, list[tuple[str, Soort]]] = {"zones": [("Zone ", inst.zone)]}
    if inst.lussen:
        tekst = "Loop {} address " if engels else "Lus {} adres "
        groepen["melders"] = [(tekst.format(s.lus), s) for s in inst.lus_soorten]
    if inst.klemmen:
        groepen["klemmen"] = [("", inst.klemmen)]
    uit = [
        PrevidiaTeller(coordinator, f"{groep}_{toestand}", _zoek(soorten, toestand))
        for toestand in ("alarm", "vooralarm", "storing", "uitgeschakeld")
        for groep, soorten in groepen.items()
    ]
    return uit + [
        PrevidiaTeller(coordinator, "timers_actief", _timers(8)),
        PrevidiaTeller(coordinator, "timers_uitgeschakeld", _timers(10)),
    ]


def _zoek(
    soorten: list[tuple[str, Soort]], toestand: str
) -> Callable[[Data], list[str] | None]:
    def zoek(data: Data) -> list[str] | None:
        uit = []
        for tekst, soort in soorten:
            if (nummers := soort.met(data, toestand)) is None:
                return None
            uit += [f"{tekst}{soort.naam(n)}" for n in nummers]
        return uit

    return zoek


def _timers(register: int) -> Callable[[Data], list[str] | None]:
    def zoek(data: Data) -> list[str] | None:
        nummers = actieve_timers(data, register)
        return None if nummers is None else [f"Timer {n}" for n in nummers]

    return zoek


async def async_setup_entry(
    hass: HomeAssistant,
    entry: PrevidiaEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    inst = coordinator.installatie
    entiteiten: list[PrevidiaEntity] = [
        PrevidiaStatus(coordinator),
        PrevidiaToegang(coordinator),
        *_tellers(coordinator),
        *(PrevidiaTimer(coordinator, n) for n in range(1, TIMERS + 1)),
    ]
    if KIEZER in inst.modules:
        entiteiten.append(PrevidiaIcoon(coordinator, "icoon_alarm", 8))
        entiteiten.append(PrevidiaIcoon(coordinator, "icoon_storing", 0))
    for soort in [*inst.kanalen, *([inst.klemmen] if inst.klemmen else [])]:
        entiteiten += [
            PrevidiaOnderdeel(coordinator, soort, n) for n in range(1, soort.aantal + 1)
        ]
    for klem, register in inst.gaswaarden:
        entiteiten += [
            PrevidiaGas(coordinator, klem, key, register + i)
            for i, key in enumerate(("gas", "twa1", "twa2", "twa3"))
        ]
    for soort, optie in (
        (inst.zone, CONF_ZONES),
        (GROEP, CONF_GROEPEN),
        *((s, s.key) for s in inst.lus_soorten),
    ):
        gekozen = lees_nummers(entry.options.get(optie, ""), soort.aantal)
        # Empty selection (or created before 1.1.0): create everything, but only
        # enable what is selected or reporting something now
        alles = inst.oud or not gekozen
        for nummer in range(1, soort.aantal + 1) if alles else gekozen:
            is_gekozen = nummer in gekozen
            meldt = bool(soort.flags(coordinator.data, nummer))
            onderdeel = PrevidiaOnderdeel(
                coordinator, soort, nummer, is_gekozen or meldt
            )
            onderdeel.gekozen = is_gekozen
            entiteiten.append(onderdeel)
    voeg_toe(hass, entry, Platform.SENSOR, entiteiten, async_add_entities)


class PrevidiaStatus(PrevidiaEntity, SensorEntity):
    _attr_device_class = SensorDeviceClass.ENUM

    def __init__(self, coordinator: PrevidiaCoordinator) -> None:
        super().__init__(coordinator, "status")
        self._toestanden = coordinator.installatie.toestanden
        self._attr_options = [*self._toestanden, NORMAAL]

    @property
    def native_value(self) -> str:
        waarde = self.coordinator.data[0]
        return next(
            (naam for naam, bit in self._toestanden.items() if waarde >> bit & 1),
            NORMAAL,
        )


class PrevidiaToegang(PrevidiaEntity, SensorEntity):
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_entity_registry_enabled_default = False

    def __init__(self, coordinator: PrevidiaCoordinator) -> None:
        super().__init__(coordinator, "toegangsniveau")

    @property
    def native_value(self) -> int:
        return self.coordinator.data[0] >> 12


class PrevidiaIcoon(PrevidiaEntity, SensorEntity):
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_entity_registry_enabled_default = False

    def __init__(self, coordinator: PrevidiaCoordinator, key: str, schuif: int) -> None:
        super().__init__(coordinator, key, "kiezer")
        self._schuif = schuif

    @property
    def available(self) -> bool:
        return super().available and 22 in self.coordinator.data

    @property
    def native_value(self) -> int | None:
        waarde = self.coordinator.data.get(22)
        return None if waarde is None else waarde >> self._schuif & 0xFF


class PrevidiaTimer(PrevidiaEntity, SensorEntity):
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = ["actief", "uitgeschakeld", NORMAAL]
    _attr_entity_registry_enabled_default = False

    def __init__(self, coordinator: PrevidiaCoordinator, nummer: int) -> None:
        super().__init__(coordinator, "timer", "timers")
        self._attr_unique_id = f"{self._attr_unique_id}_{nummer}"
        self._attr_translation_placeholders = {"nummer": str(nummer)}
        self._nummer = nummer

    @property
    def native_value(self) -> str | None:
        return timer_toestand(self.coordinator.data, self._nummer)


class PrevidiaTeller(PrevidiaEntity, SensorEntity):
    def __init__(
        self,
        coordinator: PrevidiaCoordinator,
        key: str,
        zoek: Callable[[Data], list[str] | None],
    ) -> None:
        super().__init__(coordinator, key)
        self._zoek = zoek

    @property
    def available(self) -> bool:
        return super().available and self._zoek(self.coordinator.data) is not None

    @property
    def native_value(self) -> int | None:
        lijst = self._zoek(self.coordinator.data)
        return None if lijst is None else len(lijst)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {"lijst": self._zoek(self.coordinator.data) or []}


class PrevidiaGas(PrevidiaEntity, SensorEntity):
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(
        self, coordinator: PrevidiaCoordinator, klem: str, key: str, register: int
    ) -> None:
        super().__init__(coordinator, key, "gas")
        self._attr_unique_id = f"{coordinator.config_entry.entry_id}_gas_{register}"
        self._attr_translation_placeholders = {"nummer": klem}
        self._register = register

    @property
    def available(self) -> bool:
        return super().available and self._register in self.coordinator.data

    @property
    def native_value(self) -> int | None:
        return self.coordinator.data.get(self._register)


class PrevidiaOnderdeel(PrevidiaEntity, SensorEntity):
    _attr_device_class = SensorDeviceClass.ENUM

    def __init__(
        self,
        coordinator: PrevidiaCoordinator,
        soort: Soort,
        nummer: int,
        aan: bool = True,
    ) -> None:
        super().__init__(coordinator, soort.key, soort.apparaat or soort.key)
        self._attr_translation_key = soort.vertaling or soort.key
        self._attr_entity_registry_enabled_default = aan
        self._attr_unique_id = f"{self._attr_unique_id}_{nummer}"
        self._attr_translation_placeholders = {"nummer": soort.naam(nummer)}
        self._attr_options = [*soort.bits, NORMAAL]
        self._soort, self._nummer = soort, nummer

    def _flags(self) -> list[str] | None:
        return self._soort.flags(self.coordinator.data, self._nummer)

    @property
    def available(self) -> bool:
        return super().available and self._flags() is not None

    @property
    def native_value(self) -> str | None:
        flags = self._flags()
        if flags is None:
            return None
        return flags[0] if flags else NORMAAL

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {"meldingen": self._flags() or []}
