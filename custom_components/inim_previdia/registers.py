"""Register maps for the Previdia Micro, Compact, Max and Ultra."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from typing import Any

from .const import (
    CONF_BLUSMODULES,
    CONF_GAS,
    CONF_IO4,
    CONF_IO16,
    CONF_LEDMODULES,
    CONF_LUSSEN,
    CONF_MODULES,
    CONF_RELAIS4,
    CONF_SPS,
    CONF_UITBREIDINGEN,
    CONF_VOEDINGEN,
)

MICRO, COMPACT, MAX = "micro", "compact", "max"
KIEZER, COM, BLUSSING, IFMLAN, IFMNET = "kiezer", "com", "blussing", "ifmlan", "ifmnet"


@dataclass(frozen=True)
class Model:
    naam: str
    familie: str
    max_lussen: int = 0
    max_melders: int = 240  # per loop

    @property
    def modules(self) -> tuple[str, ...]:
        if self.familie == MAX:
            return (KIEZER, IFMLAN, IFMNET)
        return (KIEZER, COM, BLUSSING)

    @property
    def aantallen(self) -> dict[str, int]:
        if self.familie == MAX:
            return {
                CONF_IO16: 4,
                CONF_IO4: 16,
                CONF_RELAIS4: 16,
                CONF_BLUSMODULES: 24,
                CONF_VOEDINGEN: 4,
                CONF_LEDMODULES: 7,
            }
        if self.familie == MICRO:
            return {CONF_UITBREIDINGEN: 4, CONF_SPS: 4}
        return {}


MODELLEN = {
    "micro": Model("Previdia Micro", MICRO),
    "c050": Model("Previdia Compact C050", COMPACT, 1, 64),
    "c100": Model("Previdia Compact C100", COMPACT, 1),
    "c200": Model("Previdia Compact C200", COMPACT, 2),
    "max": Model("Previdia Max", MAX, 16),
    "ultra": Model("Previdia Ultra", MAX, 16),
}
# Entries created before 1.1.0 have no model
STANDAARD_MODEL = "c200"


@dataclass(frozen=True)
class Bit:
    """One bit in a register; 0-7 = low byte, 8-15 = high byte."""

    key: str  # part of the unique ID, never change
    register: int
    bit: int
    klasse: str | None = None
    diagnose: bool = False
    standaard: bool = True
    apparaat: str = "centrale"
    vertaling: str = ""
    nummer: str = ""


COMPACT_BITS: list[Bit] = [
    Bit("alarm", 0, 0, "smoke"),
    Bit("vooralarm", 0, 1, "smoke"),
    Bit("vroege_waarschuwing", 0, 2, "smoke"),
    Bit("storing", 0, 3, "problem"),
    Bit("uitgeschakeld", 0, 4, "problem"),
    Bit("sirenes_actief", 0, 5, "sound"),
    Bit("sirenes_uitgeschakeld", 0, 6, "problem"),
    Bit("sirenes_storing", 0, 7, "problem"),
    Bit("nachtmodus", 0, 8),
    Bit("mute", 0, 9),
    Bit("onderzoek", 0, 10),
    Bit("zoemer_stil", 0, 11),
    Bit("batterij_storing", 1, 0, "problem"),
    Bit("batterij_laag", 1, 1, "battery"),
    Bit("net_storing", 1, 2, "problem"),
    Bit("rt_netwerk", 1, 3, None, True, False),
    Bit("aardfout", 1, 4, "problem"),
    Bit("rs485_1_storing", 1, 8, "problem", True),
    Bit("rs485_2_storing", 1, 9, "problem", True),
    Bit("centrale_alarm", 1, 11, "smoke", True, False),
    Bit("centrale_vooralarm", 1, 12, "smoke", True, False),
    Bit("centrale_melding", 1, 13, None, True, False),
    Bit("centrale_storing", 1, 14, "problem", True, False),
    Bit("centrale_uitgeschakeld", 1, 15, "problem", True, False),
    Bit("io_print_storing", 2, 0, "problem", True),
    Bit("dial_print_storing", 2, 15, "problem", True, False),
    Bit("led_module_storing", 6, 0, "problem", True),
    Bit("com_module_storing", 6, 7, "problem", True, False),
    Bit("voeding_storing", 6, 8, "problem", True),
    Bit("gsm_storing", 20, 0, "problem", True, False),
    Bit("pstn_storing", 20, 1, "problem", True, False),
    Bit("gprs_storing", 20, 2, "problem", True, False),
    Bit("alarmoproep_bezig", 20, 6, None, True, False),
    Bit("storingsoproep_bezig", 20, 7, None, True, False),
    Bit("alarmoproep_ok", 20, 8, None, True, False),
    Bit("alarmoproep_mislukt", 20, 9, "problem", True, False),
    Bit("storingsoproep_ok", 20, 10, None, True, False),
    Bit("storingsoproep_mislukt", 20, 11, "problem", True, False),
    Bit("sms_ok", 20, 12, None, True, False),
    Bit("sms_storing", 20, 13, "problem", True, False),
    Bit("oproepwachtrij_vol", 20, 14, "problem", True, False),
    Bit("monitoring_mislukt", 20, 15, "problem", True, False),
    Bit("alarmoproep_uit", 21, 0, "problem", True, False),
    Bit("storingsoproep_uit", 21, 1, "problem", True, False),
    Bit("infooproep_uit", 21, 2, "problem", True, False),
    Bit("zwak_signaal", 21, 8, "problem", True, False),
    Bit("simkaart_storing", 21, 9, "problem", True, False),
    Bit("provider_weg", 21, 10, "problem", True, False),
    Bit("kiezer_print_storing", 21, 11, "problem", True, False),
    Bit("sia_storing", 21, 15, "problem", True, False),
    Bit("espa_storing", 23, 0, "problem", True, False),
    Bit("evac_storing", 23, 1, "problem", True, False),
    Bit("com_rs485_1_storing", 23, 2, "problem", True, False),
    Bit("com_rs485_2_storing", 23, 3, "problem", True, False),
    Bit("ethernetprocessor_weg", 23, 4, "problem", True, False),
    Bit("evac_uitgeschakeld", 23, 5, "problem", True, False),
    Bit("smart485_weg", 23, 6, "problem", True, False),
    Bit("ww_verlies", 23, 7, "problem", True, False),
    Bit("ww_werkt", 23, 8, None, True, False),
    Bit("ww_pad1_config", 23, 12, None, True, False),
    Bit("ww_pad2_config", 23, 13, None, True, False),
    Bit("ww_pad1_storing", 23, 14, "problem", True, False),
    Bit("ww_pad2_storing", 23, 15, "problem", True, False),
    Bit("blus_uitgeschakeld", 25, 0, "problem", False, False),
    Bit("blus_auto_uit", 25, 1, "problem", False, False),
    Bit("blus_manueel_uit", 25, 2, "problem", False, False),
    Bit("blussing", 25, 3, "safety", False, False),
    Bit("voorblussing", 25, 4, "safety", False, False),
    Bit("blus_manuele_stop", 25, 5, None, False, False),
    Bit("blus_auto_stop", 25, 6, None, False, False),
    Bit("blus_storing", 25, 7, "problem", False, False),
    Bit("klep_open", 49, 0, "problem", True, False),
    Bit("klep_kortsluiting", 49, 1, "problem", True, False),
    Bit("relais_actief", 932, 5),
    Bit("relais_uitgeschakeld", 932, 4, "problem", True),
    Bit("herinschakelen", 1000, 0, None, True, False),
]

APPARAAT_PER_REGISTER = {
    2: "modules",
    6: "modules",
    20: KIEZER,
    21: KIEZER,
    23: COM,
    25: BLUSSING,
    49: BLUSSING,
    932: "io",
}
COMPACT_BITS = [
    replace(b, apparaat=APPARAAT_PER_REGISTER.get(b.register, "centrale"))
    for b in COMPACT_BITS
]
MODULE_VAN_BIT = {"dial_print_storing": KIEZER, "com_module_storing": COM}

MICRO_SIRENES = [
    Bit("centrale_sirenes_actief", 1, 5, "sound", True, False),
    Bit("centrale_sirenes_uitgeschakeld", 1, 6, "problem", True, False),
    Bit("centrale_sirenes_storing", 1, 7, "problem"),
]
BLUSKLEMMEN = [
    "klep_open",
    "klep_kortsluiting",
    "vrijgave_open",
    "vrijgave_kortsluiting",
    "voorblus_open",
    "voorblus_kortsluiting",
    "stop_open",
    "stop_kortsluiting",
    "druk_open",
    "druk_kortsluiting",
    "manueel_open",
    "manueel_kortsluiting",
]
SPS_BITS = {
    0: "sps_net",
    1: "sps_aardfout",
    2: "sps_batterij_weg",
    3: "sps_batterij_laag",
    4: "sps_batterij_zwak",
    5: "sps_storing",
    6: "sps_weg",
    8: "sps_a_overstroom",
    9: "sps_b_overstroom",
    10: "sps_c_overstroom",
    12: "sps_a_uit",
    13: "sps_b_uit",
    14: "sps_c_uit",
}

# Highest priority first
NORMAAL = "normaal"
ZONE_BITS = {
    "alarm": 0,
    "vooralarm": 1,
    "vroege_waarschuwing": 2,
    "storing": 3,
    "uitgeschakeld": 4,
    "rook_uitgeschakeld": 7,
    "test": 6,
}
GROEP_BITS = {"alarm": 0, "vooralarm": 1, "vroege_waarschuwing": 2, "uitgeschakeld": 4}
PUNT_BITS = {
    "alarm": 0,
    "vooralarm": 1,
    "vroege_waarschuwing": 2,
    "storing": 3,
    "uitgeschakeld": 4,
    "test": 6,
    "actief": 5,
}


RELAIS_BITS = {"uitgeschakeld": 4, "actief": 5}
IO16_BITS = {naam: bit for naam, bit in PUNT_BITS.items() if naam != "storing"}
VOEDING_BITS = {"storing": 3, "uitgeschakeld": 4, "actief": 5}


@dataclass(frozen=True)
class Soort:
    """Items stored two per register (low byte = odd number, high byte = even)."""

    key: str  # part of the unique ID, never change
    eerste: int
    aantal: int
    bits: dict[str, int]
    vertaling: str = ""
    lus: str = ""
    namen: tuple[str, ...] = ()
    apparaat: str = ""

    def naam(self, nummer: int) -> str:
        return self.namen[nummer - 1] if self.namen else str(nummer)

    def flags(self, data: dict[int, int], nummer: int) -> list[str] | None:
        waarde = data.get(self.eerste + (nummer - 1) // 2)
        if waarde is None:
            return None
        byte = waarde >> 8 if nummer % 2 == 0 else waarde & 0xFF
        return [naam for naam, bit in self.bits.items() if byte >> bit & 1]

    def met(self, data: dict[int, int], toestand: str) -> list[int] | None:
        uit = []
        for nummer in range(1, self.aantal + 1):
            flags = self.flags(data, nummer)
            if flags is None:
                return None
            if toestand in flags:
                uit.append(nummer)
        return uit


ZONE = Soort("zone", 100, 1000, ZONE_BITS)


MICRO_ZONE = replace(
    ZONE, bits={n: b for n, b in ZONE_BITS.items() if n != "rook_uitgeschakeld"}
)
GROEP = Soort("groep", 600, 240, GROEP_BITS)


def lus_soort(lus: int) -> Soort:
    return Soort(f"lus{lus}", 1001 + (lus - 1) * 120, 240, PUNT_BITS, "lus", str(lus))


def _genummerd(modules: int, per_module: int) -> tuple[str, ...]:
    return tuple(
        f"{m}.{k}" for m in range(1, modules + 1) for k in range(1, per_module + 1)
    )


def _klemmen(uitbreidingen: int) -> list[tuple[str, int, int]]:
    """(name, register, 0 = low or 1 = high byte)"""
    uit = [(f"L{n}", 720 + (n - 1) // 2, (n - 1) % 2) for n in range(1, 5)]
    uit += [(f"T{n}", 738 + (n - 1) // 2, (n - 1) % 2) for n in range(1, 5)]
    for e in range(1, uitbreidingen + 1):
        lijn, t = 722 + (e - 1) * 4, 740 + (e - 1) * 3
        uit += [
            (f"EXP{e} LINE{n}", lijn + (n - 1) // 2, (n - 1) % 2) for n in range(1, 9)
        ]
        uit += [(f"EXP{e} T{n}", t + (n - 1) // 2, (n - 1) % 2) for n in range(1, 7)]
    return uit


@dataclass(frozen=True)
class KlemSoort(Soort):
    plaatsen: tuple[tuple[int, int], ...] = ()

    def flags(self, data: dict[int, int], nummer: int) -> list[str] | None:
        register, hoog = self.plaatsen[nummer - 1]
        waarde = data.get(register)
        if waarde is None:
            return None
        byte = waarde >> 8 * hoog & 0xFF
        return [naam for naam, bit in self.bits.items() if byte >> bit & 1]


@dataclass(frozen=True)
class Installatie:
    model: Model
    lussen: int = 0
    modules: frozenset[str] = frozenset()
    aantallen: Mapping[str, int] = field(default_factory=dict)
    gas: bool = False
    oud: bool = False  # created before 1.1.0: modules exist but are disabled

    @classmethod
    def van(cls, model_key: str | None, opties: Mapping[str, Any]) -> Installatie:
        model = MODELLEN[model_key or STANDAARD_MODEL]
        oud = CONF_MODULES not in opties
        return cls(
            model,
            min(int(opties.get(CONF_LUSSEN, model.max_lussen)), model.max_lussen),
            frozenset(opties.get(CONF_MODULES, model.modules)) & set(model.modules),
            {k: min(int(opties.get(k, 0)), m) for k, m in model.aantallen.items()},
            bool(opties.get(CONF_GAS)) and model.familie == MICRO,
            oud,
        )

    @property
    def kernblok(self) -> tuple[int, int]:
        return kernblok(self.model)

    @property
    def zone(self) -> Soort:
        return MICRO_ZONE if self.model.familie == MICRO else ZONE

    @property
    def toestanden(self) -> dict[str, int]:
        return {naam: bit for naam, bit in ZONE_BITS.items() if bit < 5}

    @property
    def lus_soorten(self) -> list[Soort]:
        return [lus_soort(n) for n in range(1, self.lussen + 1)]

    @property
    def klemmen(self) -> Soort | None:
        if self.model.familie != MICRO:
            return None
        klemmen = _klemmen(self.aantallen[CONF_UITBREIDINGEN])
        return KlemSoort(
            "klem",
            720,
            len(klemmen),
            PUNT_BITS,
            namen=tuple(k[0] for k in klemmen),
            plaatsen=tuple(k[1:] for k in klemmen),
        )

    @property
    def kanalen(self) -> list[Soort]:
        if self.model.familie == COMPACT:
            return [Soort("io", 900, 4, PUNT_BITS)]
        if self.model.familie == MICRO:
            exp = self.aantallen[CONF_UITBREIDINGEN]
            namen = ("1", "2", "AUX", *(f"EXP{e}" for e in range(1, exp + 1)))
            return [Soort("io", 900, len(namen), PUNT_BITS, namen=namen)]
        uit = []
        for key, eerste, per, bits in (
            (CONF_IO16, 868, 16, IO16_BITS),
            (CONF_IO4, 900, 4, PUNT_BITS),
            (CONF_RELAIS4, 932, 4, RELAIS_BITS),
            (CONF_VOEDINGEN, 964, 3, VOEDING_BITS),
        ):
            if n := self.aantallen[key]:
                uit.append(
                    Soort(
                        key,
                        eerste,
                        n * per,
                        bits,
                        namen=_genummerd(n, per),
                        apparaat="io",
                    )
                )
        return uit

    @property
    def gaswaarden(self) -> list[tuple[str, int]]:
        """(terminal, first of four registers): gas, TWA1, TWA2, TWA3."""
        if not self.gas:
            return []
        klemmen = _klemmen(self.aantallen[CONF_UITBREIDINGEN])
        return [(naam, 1001 + 4 * i) for i, (naam, _, _) in enumerate(klemmen)]

    @property
    def blokken(self) -> list[tuple[int, int]]:
        uit = [self.kernblok, (600, 120), (1000, 1)]
        uit += [(100 + b, 125) for b in range(0, 500, 125)]
        a = self.aantallen
        if self.model.familie == MAX:
            if KIEZER in self.modules:
                uit.append((20, 3))
            for n, eerste, per in (
                (a[CONF_BLUSMODULES], 25, 1),
                (a[CONF_BLUSMODULES], 49, 1),
                (a[CONF_IO16], 868, 8),
                (a[CONF_IO4], 900, 2),
                (a[CONF_RELAIS4], 932, 2),
            ):
                if n:
                    uit.append((eerste, n * per))
            if n := a[CONF_VOEDINGEN]:
                uit.append((964, (n * 3 + 1) // 2))
        else:
            if self.modules:
                uit.append((20, 6))
            if BLUSSING in self.modules:
                uit.append((49, 1))
            uit.append((932, 1))
            uit.append((900, 2 if self.model.familie == COMPACT else 4))
        if self.model.familie == MICRO:
            uit.append((720, 32))
            if a[CONF_SPS]:
                uit.append((16, a[CONF_SPS]))
            if self.gas:
                einde = 4 * len(self.gaswaarden)
                uit += [(1001 + b, min(125, einde - b)) for b in range(0, einde, 125)]
        uit += [(s.eerste, 120) for s in self.lus_soorten]
        return uit

    @property
    def bits(self) -> list[Bit]:
        uit = []
        familie = self.model.familie
        for bit in COMPACT_BITS:
            module = MODULE_VAN_BIT.get(bit.key) or (
                bit.apparaat if bit.apparaat in (KIEZER, COM, BLUSSING) else None
            )
            if familie == MAX and not _ook_op_max(bit):
                continue
            if familie == MICRO and (
                bit.key == "sirenes_storing" or bit.register == 49
            ):
                continue
            if module and module not in self.modules:
                continue
            if familie == MAX and bit.key == "kiezer_print_storing":
                bit = replace(bit, vertaling="gsm_module_storing")
            uit.append(replace(bit, standaard=True) if module and not self.oud else bit)
        for lus in range(1, self.lussen + 1):
            for soort, register in (("storing", 12), ("uitgeschakeld", 13)):
                uit.append(
                    Bit(
                        f"lus{lus}_{soort}",
                        register,
                        lus - 1,
                        "problem",
                        vertaling=f"lus_{soort}",
                        nummer=str(lus),
                    )
                )
        if familie == MICRO:
            uit += MICRO_SIRENES
            if BLUSSING in self.modules:
                uit += _blusklemmen(1, "", ["stopuit_open", "stopuit_kortsluiting"])
            for n in range(1, self.aantallen[CONF_SPS] + 1):
                uit += [
                    Bit(
                        f"{key}_{n}",
                        15 + n,
                        bit,
                        "problem",
                        True,
                        apparaat="modules",
                        vertaling=key,
                        nummer=str(n),
                    )
                    for bit, key in SPS_BITS.items()
                ]
        if familie == MAX:
            uit += self._max_modules()
        return uit

    def _modules_en_voedingen(self) -> list[Bit]:
        a = self.aantallen
        blusmodules = a[CONF_BLUSMODULES]
        reeksen = [
            ("IFM2L", (self.lussen + 1) // 2, 2, 0),  # two loops per module
            ("IFM16IO", a[CONF_IO16], 2, 8),
            ("IFMEXT", min(blusmodules, 16), 3, 0),
            ("IFM4IO", a[CONF_IO4], 5, 0),
            ("FPMLED", a[CONF_LEDMODULES], 6, 0),
            ("IFM4R", a[CONF_RELAIS4], 7, 0),
        ]
        namen = [
            (f"{naam} {n}", register, start + n - 1)
            for naam, aantal, register, start in reeksen
            for n in range(1, aantal + 1)
        ]
        namen += [(f"IFMEXT {n}", 4, n - 17) for n in range(17, blusmodules + 1)]
        for module, naam, bit in (
            (IFMLAN, "IFMLAN", 12),
            (IFMNET, "IFMNET", 14),
            (KIEZER, "IFMDIAL", 15),
        ):
            if module in self.modules:
                namen.append((naam, 2, bit))
        uit = [
            Bit(
                f"module_{naam.lower().replace(' ', '_')}",
                register,
                bit,
                "problem",
                True,
                apparaat="modules",
                vertaling="module_storing",
                nummer=naam,
            )
            for naam, register, bit in namen
        ]
        uit += [
            Bit(
                f"voedingsmodule_{n}",
                6,
                7 + n,
                "problem",
                True,
                apparaat="modules",
                vertaling="voedingsmodule_storing",
                nummer=str(n),
            )
            for n in range(1, a[CONF_VOEDINGEN] + 1)
        ]
        return uit

    def _max_modules(self) -> list[Bit]:
        a = self.aantallen
        uit = self._modules_en_voedingen()
        uit.append(Bit("cpu_noodbedrijf", 2, 13, "problem", True, apparaat="modules"))
        for n in range(1, a[CONF_BLUSMODULES] + 1):
            uit += [
                Bit(
                    f"{b.key}_{n}",
                    24 + n,
                    b.bit,
                    b.klasse,
                    b.diagnose,
                    apparaat=f"blussing{n}",
                    vertaling=b.key,
                )
                for b in COMPACT_BITS
                if b.register == 25
            ]
            uit += _blusklemmen(n, f"_{n}", ["hold_open", "hold_kortsluiting"])
        return uit


def kernblok(model: Model) -> tuple[int, int]:
    """The Micro does not have registers 12 and 13."""
    return (0, 12) if model.familie == MICRO else (0, 14)


def _ook_op_max(bit: Bit) -> bool:
    if bit.register == 0:
        return bit.bit not in (5, 6, 7)
    if bit.register == 1:
        return bit.bit < 10
    if bit.register == 21:
        return bit.bit != 15
    return bit.register in (20, 1000)


def _blusklemmen(module: int, achtervoegsel: str, laatste: list[str]) -> list[Bit]:
    apparaat = BLUSSING if not achtervoegsel else f"blussing{module}"
    return [
        Bit(
            f"{key}{achtervoegsel}",
            48 + module,
            bit,
            "problem",
            True,
            apparaat=apparaat,
            vertaling=key,
        )
        for bit, key in enumerate([*BLUSKLEMMEN, *laatste])
    ]


TIMERS = 32


def timer_toestand(data: dict[int, int], nummer: int) -> str | None:
    register, bit = divmod(nummer - 1, 16)
    actief, uit = data.get(8 + register), data.get(10 + register)
    if actief is None or uit is None:
        return None
    if uit >> bit & 1:
        return "uitgeschakeld"
    return "actief" if actief >> bit & 1 else NORMAAL


def actieve_timers(data: dict[int, int], eerste: int) -> list[int] | None:
    if eerste not in data or eerste + 1 not in data:
        return None
    samen = data[eerste] | data[eerste + 1] << 16
    return [t + 1 for t in range(32) if samen >> t & 1]


def lees_nummers(tekst: str, maximum: int) -> list[int]:
    """Parse '1-5, 8' or 'all'. Raises ValueError if invalid."""
    if tekst.strip().lower() in ("alles", "all"):
        return list(range(1, maximum + 1))
    uit: set[int] = set()
    for deel in tekst.replace(";", ",").split(","):
        if not (deel := deel.strip()):
            continue
        van, streep, tot = deel.partition("-")
        begin = int(van)
        einde = int(tot) if streep else begin
        if not 1 <= begin <= einde <= maximum:
            raise ValueError(deel)
        uit.update(range(begin, einde + 1))
    return sorted(uit)
