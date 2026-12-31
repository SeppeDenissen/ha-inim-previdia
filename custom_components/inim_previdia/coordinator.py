from __future__ import annotations

import logging
from datetime import timedelta

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import CONF_INTERVAL, CONF_MODEL, CONF_UNIT, DEFAULT_INTERVAL, DOMAIN
from .modbus import GeenVerbinding, ModbusFout, PrevidiaLezer
from .registers import Installatie

_LOGGER = logging.getLogger(__name__)

type PrevidiaEntry = ConfigEntry[PrevidiaCoordinator]


class PrevidiaCoordinator(DataUpdateCoordinator[dict[int, int]]):
    config_entry: PrevidiaEntry

    def __init__(self, hass: HomeAssistant, entry: PrevidiaEntry) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=timedelta(
                seconds=entry.options.get(CONF_INTERVAL, DEFAULT_INTERVAL)
            ),
        )
        self.installatie = Installatie.van(entry.data.get(CONF_MODEL), entry.options)
        self.lezer = PrevidiaLezer(
            entry.data[CONF_HOST], entry.data[CONF_PORT], entry.data[CONF_UNIT]
        )
        self.niet_ondersteund: set[tuple[int, int]] = set()
        self._verkend = False

    async def _async_update_data(self) -> dict[int, int]:
        data: dict[int, int] = {}
        kernblok = self.installatie.kernblok
        try:
            for blok in self.installatie.blokken:
                if blok in self.niet_ondersteund:
                    continue
                try:
                    waarden = await self.lezer.lees(*blok)
                except (ModbusFout, GeenVerbinding) as fout:
                    tijdelijk = isinstance(fout, ModbusFout) and fout.tijdelijk
                    if blok == kernblok or self._verkend or tijdelijk:
                        raise
                    # First poll: if the panel still answers, it does not know this block
                    await self.lezer.lees(*kernblok)
                    _LOGGER.warning(
                        "Registers %s-%s are not supported by this panel: %s",
                        blok[0],
                        blok[0] + blok[1] - 1,
                        fout,
                    )
                    self.niet_ondersteund.add(blok)
                    continue
                data.update(enumerate(waarden, blok[0]))
        except (ModbusFout, GeenVerbinding) as fout:
            raise UpdateFailed(f"Could not read the panel: {fout}") from fout
        self._verkend = True
        return data
