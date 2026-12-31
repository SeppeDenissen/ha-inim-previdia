import json
from pathlib import Path

import pytest

from custom_components.inim_previdia.registers import (
    GROEP,
    MODELLEN,
    ZONE,
    Installatie,
    actieve_timers,
    lees_nummers,
    lus_soort,
    timer_toestand,
)

MAP = Path(__file__).parent.parent / "custom_components/inim_previdia"


def vol(model: str) -> Installatie:
    m = MODELLEN[model]
    return Installatie.van(
        model, {"lussen": 16, "modules": list(m.modules), "gas": True, **m.aantallen}
    )


def registers_van(soort) -> set[int]:
    if plaatsen := getattr(soort, "plaatsen", None):
        return {r for r, _ in plaatsen}
    return {soort.eerste + (n - 1) // 2 for n in range(1, soort.aantal + 1)}


def test_oneven_nummer_is_lage_byte():
    data = {100: 0x0801}
    assert ZONE.flags(data, 1) == ["alarm"]
    assert ZONE.flags(data, 2) == ["storing"]
    assert ZONE.flags(data, 3) is None


def test_laatste_nummers():
    assert ZONE.flags({599: 0x0100}, 1000) == ["alarm"]
    assert GROEP.flags({719: 0x0100}, 240) == ["alarm"]
    assert lus_soort(2).flags({1240: 0x0100}, 240) == ["alarm"]
    assert lus_soort(16).flags({2801: 0x0001}, 1) == ["alarm"]
    assert lus_soort(16).flags({2920: 0x0100}, 240) == ["alarm"]


def test_max_kanalen_staan_op_de_plaats():
    soorten = {s.key: s for s in vol("max").kanalen}
    laatste = {
        "io16": (899, "4.16"),
        "io4": (931, "16.4"),
        "relais4": (963, "16.4"),
        "voedingen": (969, "4.3"),
    }
    for key, (register, naam) in laatste.items():
        soort = soorten[key]
        assert soort.naam(soort.aantal) == naam
        assert max(registers_van(soort)) == register
    voeding = soorten["voedingen"]
    assert voeding.naam(4) == "2.1"  # register 965, high byte
    assert voeding.flags({965: 0x0800}, 4) == ["storing"]


def test_micro_klemmen_en_gas_staan_op_de_plaats():
    micro = vol("micro")
    klemmen = micro.klemmen
    plaats = dict(zip(klemmen.namen, klemmen.plaatsen, strict=True))
    assert plaats["L4"] == (721, 1)
    assert plaats["T1"] == (738, 0)
    assert plaats["EXP1 LINE1"] == (722, 0)
    assert plaats["EXP4 LINE8"] == (737, 1)
    assert plaats["EXP1 T1"] == (740, 0)
    assert plaats["EXP4 T6"] == (751, 1)
    assert len(set(plaats.values())) == 64
    gas = dict(micro.gaswaarden)
    assert (gas["L1"], gas["L4"], gas["T1"], gas["T4"]) == (1001, 1013, 1017, 1029)
    assert (gas["EXP1 LINE1"], gas["EXP1 T6"]) == (1033, 1085)
    assert (gas["EXP3 LINE1"], gas["EXP4 T6"]) == (1145, 1253)
    assert micro.kanalen[0].namen == ("1", "2", "AUX", "EXP1", "EXP2", "EXP3", "EXP4")


def test_max_modules_en_blussing():
    bits = {b.key: b for b in vol("max").bits}
    plaats = {k: (b.register, b.bit) for k, b in bits.items()}
    assert plaats["module_ifm2l_8"] == (2, 7)
    assert plaats["module_ifm16io_4"] == (2, 11)
    assert plaats["module_ifmext_16"] == (3, 15)
    assert plaats["module_ifmext_24"] == (4, 7)
    assert plaats["voedingsmodule_4"] == (6, 11)
    assert plaats["module_fpmled_7"] == (6, 6)
    assert plaats["blussing_24"] == (48, 3)
    assert plaats["hold_kortsluiting_24"] == (72, 13)
    assert plaats["lus16_storing"] == (12, 15)
    assert not {
        "sirenes_actief",
        "centrale_alarm",
        "sia_storing",
        "relais_actief",
    } & set(bits)


def test_enkel_de_micro_heeft_gemeten_gaswaarden():
    assert [m for m in MODELLEN if vol(m).gaswaarden] == ["micro"]


def test_compact_met_een_lus():
    c100 = Installatie.van("c100", {"lussen": 2, "modules": []})
    assert c100.lussen == 1
    assert (1121, 120) not in c100.blokken
    assert "lus2_storing" not in {b.key for b in c100.bits}
    assert not {b.key for b in c100.bits} & {"gsm_storing", "espa_storing", "blussing"}


def test_timers():
    data = {8: 1, 9: 0x8000, 10: 1, 11: 0}
    assert actieve_timers(data, 8) == [1, 32]
    assert timer_toestand(data, 1) == "uitgeschakeld"
    assert timer_toestand(data, 32) == "actief"
    assert timer_toestand(data, 2) == "normaal"


def test_nummers_lezen():
    assert lees_nummers("1-3, 8;2", 10) == [1, 2, 3, 8]
    assert lees_nummers("alles", 3) == [1, 2, 3]
    assert lees_nummers("", 3) == []


@pytest.mark.parametrize("tekst", ["0", "11", "5-2", "abc", "1-"])
def test_foute_nummers(tekst):
    with pytest.raises(ValueError):
        lees_nummers(tekst, 10)


@pytest.mark.parametrize("model", MODELLEN)
def test_alles_wat_getoond_wordt_wordt_ook_gelezen(model):
    inst = vol(model)
    assert all(1 <= aantal <= 125 for _, aantal in inst.blokken)
    gelezen = {
        r for start, aantal in inst.blokken for r in range(start, start + aantal)
    }
    assert len(gelezen) == sum(aantal for _, aantal in inst.blokken)
    bits = inst.bits
    assert {b.register for b in bits} <= gelezen
    assert len({b.key for b in bits}) == len(bits)
    assert len({(b.register, b.bit) for b in bits}) == len(bits)
    soorten = [inst.zone, GROEP, *inst.lus_soorten, *inst.kanalen]
    soorten += [inst.klemmen] if inst.klemmen else []
    for soort in soorten:
        assert registers_van(soort) <= gelezen


@pytest.mark.parametrize("taal", ["nl", "en"])
@pytest.mark.parametrize("model", MODELLEN)
def test_alles_heeft_een_naam(taal, model):
    teksten = json.loads((MAP / f"translations/{taal}.json").read_text("utf-8"))
    inst = vol(model)
    apparaten = {b.apparaat for b in inst.bits} | {s.apparaat for s in inst.kanalen}
    apparaten = {
        a.rstrip("0123456789") + "_nummer" * a[-1:].isdigit() for a in apparaten
    }
    assert apparaten - {""} <= set(teksten["device"])
    assert {b.vertaling or b.key for b in inst.bits} <= set(
        teksten["entity"]["binary_sensor"]
    )
    sensoren = teksten["entity"]["sensor"]
    soorten = [inst.zone, GROEP, *inst.lus_soorten, *inst.kanalen]
    for soort in soorten + ([inst.klemmen] if inst.klemmen else []):
        assert {*soort.bits, "normaal"} <= set(
            sensoren[soort.vertaling or soort.key]["state"]
        )
    stap = teksten["config"]["step"]["onderdelen"]["data"]
    assert set(inst.model.aantallen) <= set(stap)
    assert set(inst.model.modules) <= set(teksten["selector"]["modules"]["options"])
    assert model in teksten["selector"]["model"]["options"]


def test_talen_hebben_dezelfde_sleutels():
    def sleutels(d, pad=""):
        for k, v in d.items():
            yield from (
                sleutels(v, f"{pad}.{k}") if isinstance(v, dict) else [f"{pad}.{k}"]
            )

    nl, en = (
        set(sleutels(json.loads((MAP / f"translations/{t}.json").read_text("utf-8"))))
        for t in ("nl", "en")
    )
    assert nl == en
