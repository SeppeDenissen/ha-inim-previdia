from homeassistant.config_entries import SOURCE_USER, ConfigEntryState
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.inim_previdia.const import DOMAIN


def _invoer(poort):
    return {"host": "127.0.0.1", "port": poort, "unit": 1}


async def _start(hass, centrale, opties=None):
    entry = MockConfigEntry(
        domain=DOMAIN, title="Proef", data=_invoer(centrale.poort), options=opties or {}
    )
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


def _item(hass, entry, soort, key):
    register = er.async_get(hass)
    eid = register.async_get_entity_id(soort, DOMAIN, f"{entry.entry_id}_{key}")
    return register.async_get(eid) if eid else None


def _staat(hass, entry, soort, key):
    item = _item(hass, entry, soort, key)
    return hass.states.get(item.entity_id) if item else None


async def test_alarm_en_enkel_lezen(hass, centrale):
    centrale.registers = {0: 1, 100: 1}
    entry = await _start(hass, centrale, {"zones": "3"})
    assert entry.state is ConfigEntryState.LOADED
    assert _staat(hass, entry, "sensor", "status").state == "alarm"
    assert _staat(hass, entry, "binary_sensor", "alarm").state == "on"
    assert _staat(hass, entry, "sensor", "zone_1").state == "alarm"
    assert _staat(hass, entry, "sensor", "zone_3").state == "normaal"
    assert _item(hass, entry, "sensor", "zone_4").disabled_by
    teller = _staat(hass, entry, "sensor", "zones_alarm")
    assert (teller.state, teller.attributes["lijst"]) == ("1", ["Zone 1"])
    assert centrale.functiecodes == {4}
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_verbinding_weg_en_terug(hass, centrale):
    entry = await _start(hass, centrale)
    coordinator = entry.runtime_data
    await centrale.stop()
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert _staat(hass, entry, "binary_sensor", "verbinding").state == "off"
    assert _staat(hass, entry, "sensor", "status").state == "unavailable"
    await centrale.start()
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert _staat(hass, entry, "sensor", "status").state == "normaal"
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_verbroken_verbinding_geeft_geen_onderbreking(hass, centrale):
    entry = await _start(hass, centrale)
    centrale.verbreek()
    centrale.registers = {0: 1}
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()
    assert entry.runtime_data.last_update_success
    assert _staat(hass, entry, "sensor", "status").state == "alarm"
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_bezette_centrale_schrapt_geen_registers(hass, centrale):
    """A temporary error at startup must not remove zones."""
    centrale.onbekend, centrale.foutcode = {100}, 6
    entry = await _start(hass, centrale)
    assert entry.state is ConfigEntryState.SETUP_RETRY
    centrale.onbekend = set()
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.runtime_data.niet_ondersteund == set()
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_onbekend_blok_blokkeert_de_rest_niet(hass, centrale):
    centrale.onbekend = {932}
    entry = await _start(hass, centrale)
    assert entry.state is ConfigEntryState.LOADED
    assert _staat(hass, entry, "binary_sensor", "relais_actief").state == "unavailable"
    assert _staat(hass, entry, "sensor", "status").state == "normaal"
    assert await hass.config_entries.async_unload(entry.entry_id)


async def _stap(hass, flow, invoer):
    return await hass.config_entries.flow.async_configure(flow["flow_id"], invoer)


async def _begin(hass, centrale, model):
    flow = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    return await _stap(hass, flow, {**_invoer(centrale.poort), "model": model})


async def test_compact_toevoegen(hass, centrale):
    flow = await _begin(hass, centrale, "c050")
    assert flow["step_id"] == "onderdelen"
    assert "lussen" not in flow["data_schema"].schema
    flow = await _stap(hass, flow, {"zones": "1001"})
    assert flow["errors"] == {"zones": "ongeldige_nummers"}
    flow = await _stap(hass, flow, {"zones": "1-2", "modules": ["kiezer"]})
    assert flow["step_id"] == "lussen"
    flow = await _stap(hass, flow, {"lus1": "1-65"})
    assert flow["errors"] == {"lus1": "te_veel"}
    flow = await _stap(hass, flow, {"lus1": "1-3"})
    assert flow["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    entry = flow["result"]
    assert _staat(hass, entry, "sensor", "zone_2").state == "normaal"
    assert _staat(hass, entry, "sensor", "lus1_3").state == "normaal"
    assert _item(hass, entry, "sensor", "lus1_4") is None
    assert _item(hass, entry, "sensor", "lus2_1") is None
    assert _staat(hass, entry, "binary_sensor", "gsm_storing").state == "off"
    assert _item(hass, entry, "binary_sensor", "espa_storing") is None
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_max_met_drie_lussen(hass, centrale):
    centrale.registers = {0: 1, 1241: 0x0001, 2: 1 << 1, 964: 0x0008}
    flow = await _begin(hass, centrale, "max")
    flow = await _stap(
        hass,
        flow,
        {"lussen": 3, "zones": "1-5", "groepen": "1", "voedingen": 1, "io4": 2},
    )
    flow = await _stap(hass, flow, {f"lus{n}": "1-4" for n in (1, 2, 3)})
    await hass.async_block_till_done()
    entry = flow["result"]
    assert _staat(hass, entry, "sensor", "lus3_1").state == "alarm"
    teller = _staat(hass, entry, "sensor", "melders_alarm")
    assert teller.attributes["lijst"] == ["Loop 3 address 1"]
    assert _staat(hass, entry, "binary_sensor", "module_ifm2l_2").state == "on"
    assert _staat(hass, entry, "sensor", "voedingen_1").state == "storing"
    assert _staat(hass, entry, "sensor", "io4_8").state == "normaal"
    assert _item(hass, entry, "sensor", "lus4_1") is None
    assert _item(hass, entry, "binary_sensor", "sirenes_actief") is None
    assert not {s for s in centrale.gevraagd if s > 1241}
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_micro_met_uitbreiding_en_gas(hass, centrale):
    centrale.registers = {722: 0x0100, 1033: 42, 16: 1, 1: 1 << 7}
    centrale.onbekend = {12}
    flow = await _begin(hass, centrale, "micro")
    flow = await _stap(
        hass,
        flow,
        {"zones": "1-10", "groepen": "1", "uitbreidingen": 1, "sps": 1, "gas": True},
    )
    assert flow["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    entry = flow["result"]
    teller = _staat(hass, entry, "sensor", "klemmen_alarm")
    assert teller.attributes["lijst"] == ["EXP1 LINE2"]
    assert _staat(hass, entry, "sensor", "gas_1033").state == "42"
    assert _staat(hass, entry, "binary_sensor", "sps_net_1").state == "on"
    assert (
        _staat(hass, entry, "binary_sensor", "centrale_sirenes_storing").state == "on"
    )
    assert _item(hass, entry, "sensor", "melders_alarm") is None
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_onderdelen_achteraf_wijzigen(hass, centrale):
    entry = await _start(hass, centrale, {"zones": "1-3", "modules": [], "lussen": 2})
    assert _staat(hass, entry, "sensor", "zone_3")
    flow = await hass.config_entries.options.async_init(entry.entry_id)
    assert flow["step_id"] == "onderdelen"
    flow = await hass.config_entries.options.async_configure(
        flow["flow_id"], {"lussen": 1, "zones": "1-2", "modules": ["com"]}
    )
    flow = await hass.config_entries.options.async_configure(
        flow["flow_id"], {"lus1": "7"}
    )
    assert flow["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert _item(hass, entry, "sensor", "zone_3") is None
    assert _item(hass, entry, "binary_sensor", "lus2_storing") is None
    assert _staat(hass, entry, "sensor", "lus1_7").state == "normaal"
    assert _staat(hass, entry, "binary_sensor", "espa_storing").state == "off"
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_model_wijzigen(hass, centrale):
    entry = await _start(hass, centrale)
    flow = await entry.start_reconfigure_flow(hass)
    flow = await _stap(hass, flow, {**_invoer(centrale.poort), "model": "c100"})
    assert flow["reason"] == "reconfigure_successful"
    await hass.async_block_till_done()
    assert _item(hass, entry, "sensor", "lus1_1") is not None
    assert _item(hass, entry, "sensor", "lus2_1") is None
    apparaten = dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)
    namen = {
        id_[1].removeprefix(f"{entry.entry_id}_")
        for a in apparaten
        for id_ in a.identifiers
    }
    assert "lus1" in namen
    assert "lus2" not in namen
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_zelfde_adres_als_andere_centrale(hass, centrale):
    entry = await _start(hass, centrale)
    ander = MockConfigEntry(domain=DOMAIN, data={**_invoer(centrale.poort), "unit": 2})
    ander.add_to_hass(hass)
    flow = await ander.start_reconfigure_flow(hass)
    flow = await _stap(hass, flow, {**_invoer(centrale.poort), "model": "c200"})
    assert flow["reason"] == "already_configured"
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_bijwerken_vanaf_1_0_0(hass, centrale):
    """Entries from before the model selection keep all their entities."""
    entry = await _start(hass, centrale, {"zones": "", "lus1": "", "interval": 5})
    items = er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)
    ids = {i.unique_id.removeprefix(f"{entry.entry_id}_") for i in items}
    verwacht = {f"zone_{n}" for n in range(1, 1001)} | {
        f"groep_{n}" for n in range(1, 241)
    }
    verwacht |= {f"lus{lus}_{n}" for lus in (1, 2) for n in range(1, 241)}
    verwacht |= {f"io_{n}" for n in range(1, 5)} | {f"timer_{n}" for n in range(1, 33)}
    verwacht |= {
        "status",
        "icoon_alarm",
        "melders_storing",
        "lus2_uitgeschakeld",
        "ww_werkt",
    }
    assert verwacht <= ids
    assert _item(hass, entry, "binary_sensor", "gsm_storing").disabled_by is not None
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_geen_centrale(hass, centrale):
    await centrale.stop()
    flow = await _begin(hass, centrale, "c200")
    assert flow["errors"] == {"base": "geen_verbinding"}
