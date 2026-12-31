from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant.config_entries import (
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlowWithReload,
)
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import callback
from homeassistant.helpers.selector import (
    BooleanSelector,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
)

from .const import (
    CONF_GAS,
    CONF_GROEPEN,
    CONF_INTERVAL,
    CONF_LUSSEN,
    CONF_MODEL,
    CONF_MODULES,
    CONF_UNIT,
    CONF_ZONES,
    DEFAULT_INTERVAL,
    DEFAULT_POORT,
    DEFAULT_UNIT,
    DOMAIN,
)
from .coordinator import PrevidiaEntry
from .modbus import GeenVerbinding, ModbusFout, PrevidiaLezer
from .registers import (
    GROEP,
    MICRO,
    MODELLEN,
    STANDAARD_MODEL,
    ZONE,
    Model,
    kernblok,
    lees_nummers,
)

ADRESSEN_PER_LUS = 240


def _getal(minimum: int, maximum: int) -> vol.All:
    return vol.All(
        NumberSelector(
            NumberSelectorConfig(min=minimum, max=maximum, mode=NumberSelectorMode.BOX)
        ),
        vol.Coerce(int),
    )


VERBINDING = vol.Schema(
    {
        vol.Required(CONF_MODEL): SelectSelector(
            SelectSelectorConfig(
                options=list(MODELLEN),
                mode=SelectSelectorMode.DROPDOWN,
                translation_key=CONF_MODEL,
            )
        ),
        vol.Required(CONF_HOST): str,
        vol.Required(CONF_PORT, default=DEFAULT_POORT): _getal(1, 65535),
        vol.Required(CONF_UNIT, default=DEFAULT_UNIT): _getal(1, 247),
    }
)


def _onderdelen_schema(model: Model) -> vol.Schema:
    velden: dict[Any, Any] = {}
    if model.max_lussen > 1:
        velden[vol.Required(CONF_LUSSEN, default=2)] = _getal(1, model.max_lussen)
    velden[vol.Optional(CONF_ZONES, default="")] = str
    velden[vol.Optional(CONF_GROEPEN, default="")] = str
    if model.modules:
        velden[vol.Optional(CONF_MODULES, default=[])] = SelectSelector(
            SelectSelectorConfig(
                options=list(model.modules),
                multiple=True,
                mode=SelectSelectorMode.LIST,
                translation_key=CONF_MODULES,
            )
        )
    for key, maximum in model.aantallen.items():
        velden[vol.Required(key, default=0)] = _getal(0, maximum)
    if model.familie == MICRO:
        velden[vol.Required(CONF_GAS, default=False)] = BooleanSelector()
    velden[vol.Required(CONF_INTERVAL, default=DEFAULT_INTERVAL)] = _getal(2, 300)
    return vol.Schema(velden)


def _lussen_schema(lussen: int) -> vol.Schema:
    return vol.Schema(
        {vol.Optional(f"lus{n}", default=""): str for n in range(1, lussen + 1)}
    )


def _controleer(
    invoer: dict[str, Any], maxima: dict[str, tuple[int, int]]
) -> dict[str, str]:
    """Validate number ranges; maxima = {field: (highest number, allowed count)}."""
    fouten = {}
    for veld, (hoogste, aantal) in maxima.items():
        try:
            nummers = lees_nummers(invoer.get(veld, ""), hoogste)
        except ValueError:
            fouten[veld] = "ongeldige_nummers"
        else:
            if len(nummers) > aantal:
                fouten[veld] = "te_veel"
    return fouten


async def _test(data: dict[str, Any]) -> dict[str, str]:
    lezer = PrevidiaLezer(data[CONF_HOST], data[CONF_PORT], data[CONF_UNIT])
    try:
        await lezer.lees(*kernblok(MODELLEN[data[CONF_MODEL]]))
    except GeenVerbinding:
        return {"base": "geen_verbinding"}
    except ModbusFout:
        return {"base": "modbus_fout"}
    finally:
        await lezer.sluit()
    return {}


class OnderdelenStappen:
    _model: Model
    _huidig: dict[str, Any]
    _opties: dict[str, Any]

    def _klaar(self) -> ConfigFlowResult:
        raise NotImplementedError

    async def async_step_onderdelen(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        fouten: dict[str, str] = {}
        if user_input is not None:
            fouten = _controleer(
                user_input,
                {
                    CONF_ZONES: (ZONE.aantal, ZONE.aantal),
                    CONF_GROEPEN: (GROEP.aantal, GROEP.aantal),
                },
            )
            if not fouten:
                self._opties = {CONF_LUSSEN: self._model.max_lussen, **user_input}
                if self._opties[CONF_LUSSEN]:
                    return await self.async_step_lussen()
                return self._klaar()
        return self.async_show_form(
            step_id="onderdelen",
            data_schema=self.add_suggested_values_to_schema(
                _onderdelen_schema(self._model), user_input or self._huidig
            ),
            errors=fouten,
            description_placeholders={"model": self._model.naam},
        )

    async def async_step_lussen(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        fouten: dict[str, str] = {}
        lussen = self._opties[CONF_LUSSEN]
        if user_input is not None:
            grens = (ADRESSEN_PER_LUS, self._model.max_melders)
            fouten = _controleer(
                user_input, {f"lus{n}": grens for n in range(1, lussen + 1)}
            )
            if not fouten:
                self._opties |= user_input
                return self._klaar()
        return self.async_show_form(
            step_id="lussen",
            data_schema=self.add_suggested_values_to_schema(
                _lussen_schema(lussen), user_input or self._huidig
            ),
            errors=fouten,
            description_placeholders={
                "model": self._model.naam,
                "maximum": str(self._model.max_melders),
            },
        )


class PrevidiaConfigFlow(OnderdelenStappen, ConfigFlow, domain=DOMAIN):
    VERSION = 1

    def __init__(self) -> None:
        self._data: dict[str, Any] = {}
        self._huidig = {}
        self._opties = {}

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: PrevidiaEntry) -> PrevidiaOptionsFlow:
        return PrevidiaOptionsFlow()

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        fouten: dict[str, str] = {}
        if user_input is not None:
            self._async_abort_entries_match(
                {k: user_input[k] for k in (CONF_HOST, CONF_PORT, CONF_UNIT)}
            )
            fouten = await _test(user_input)
            if not fouten:
                self._data = user_input
                self._model = MODELLEN[user_input[CONF_MODEL]]
                return await self.async_step_onderdelen()
        return self.async_show_form(
            step_id="user",
            data_schema=self.add_suggested_values_to_schema(VERBINDING, user_input),
            errors=fouten,
        )

    def _klaar(self) -> ConfigFlowResult:
        return self.async_create_entry(
            title="Previdia", data=self._data, options=self._opties
        )

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        entry = self._get_reconfigure_entry()
        fouten: dict[str, str] = {}
        if user_input is not None:
            if any(
                ander.entry_id != entry.entry_id
                and all(
                    ander.data[k] == user_input[k]
                    for k in (CONF_HOST, CONF_PORT, CONF_UNIT)
                )
                for ander in self._async_current_entries()
            ):
                return self.async_abort(reason="already_configured")
            fouten = await _test(user_input)
            if not fouten:
                return self.async_update_reload_and_abort(
                    entry, data_updates=user_input
                )
        return self.async_show_form(
            step_id="reconfigure",
            data_schema=self.add_suggested_values_to_schema(
                VERBINDING, user_input or {CONF_MODEL: STANDAARD_MODEL, **entry.data}
            ),
            errors=fouten,
        )


class PrevidiaOptionsFlow(OnderdelenStappen, OptionsFlowWithReload):
    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        entry = self.config_entry
        self._model = MODELLEN[entry.data.get(CONF_MODEL, STANDAARD_MODEL)]
        self._huidig = dict(entry.options)
        return await self.async_step_onderdelen()

    def _klaar(self) -> ConfigFlowResult:
        return self.async_create_entry(data=self._opties)
