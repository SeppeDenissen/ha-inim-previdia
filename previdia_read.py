"""Reads all Modbus registers of an Inim Previdia Compact and shows them in plain words.

READ ONLY: this script can only send function code 04 (Read Input Registers).
No extra packages needed, plain Python 3.8 or newer is enough.

  python previdia_read.py --ip 1.2.3.4     read everything once
  ... --follow                             then show changes live (Ctrl+C stops)
  ... --port 502 --unit 1                  other port or other Modbus address
"""
import argparse
import csv
import socket
import struct
import sys
import time
from datetime import datetime

BLOKKEN = [(0, 13), (20, 25), (49, 49), (100, 599), (600, 719),
           (868, 899), (900, 901), (932, 932), (1000, 1000),
           (1001, 1240), (902, 931), (933, 969)]
MAX_PER_KEER = 125
MAX_TIMEOUTS = 12

ZONE = {0: "ALARM", 1: "pre-alarm", 2: "early warning", 3: "fault",
        4: "disabled", 6: "test", 7: "smoke detection disabled"}
GROEP = {0: "ALARM", 1: "pre-alarm", 2: "early warning", 4: "disabled"}
PUNT = {0: "ALARM", 1: "pre-alarm", 2: "early warning", 3: "fault",
        4: "disabled", 5: "output active", 6: "input activated in test mode"}
RELAIS = {4: "disabled", 5: "output active"}

SPECIAAL = {
    0: ("Panel status 1", {
        0: "ALARM", 1: "pre-alarm", 2: "early warning", 3: "fault",
        4: "something disabled", 5: "sounders/beacons active",
        6: "sounders/beacons disabled", 7: "sounder/beacon fault",
        8: "night mode", 9: "mute", 10: "investigation",
        11: "buzzer silenced"}),
    1: ("Panel status 2", {
        0: "battery fault", 1: "battery almost empty", 2: "mains or network fault ('fault on network')",
        3: "RT network", 4: "earth fault", 8: "+24V RS485-1 fault",
        9: "+24V RS485-2 fault", 11: "panel in alarm", 12: "panel in pre-alarm",
        13: "panel has a notification", 14: "panel in fault",
        15: "panel disabled"}),
    2: ("Board faults 1", {0: "I/O board fault", 15: "PREVIDIA-C-DIAL fault"}),
    6: ("Board faults 2", {0: "LED module fault", 7: "PREVIDIA-C-COM fault",
                              8: "power supply module fault"}),
    8: ("Active timers 1-16", {b: f"timer {b + 1} active" for b in range(16)}),
    9: ("Active timers 17-32", {b: f"timer {b + 17} active" for b in range(16)}),
    10: ("Disabled timers 1-16", {b: f"timer {b + 1} disabled" for b in range(16)}),
    11: ("Disabled timers 17-32", {b: f"timer {b + 17} disabled" for b in range(16)}),
    12: ("Loop fault", {0: "loop 1 fault", 1: "loop 2 fault"}),
    13: ("Loop disabled", {0: "loop 1 disabled", 1: "loop 2 disabled"}),
    20: ("Dialler 1", {
        0: "GSM fault", 1: "PSTN fault", 2: "GPRS fault",
        6: "alarm call in progress", 7: "fault call in progress", 8: "alarm call succeeded",
        9: "alarm call failed", 10: "fault call succeeded",
        11: "fault call failed", 12: "SMS OK", 13: "SMS fault",
        14: "call queue full", 15: "monitoring failed"}),
    21: ("Dialler 2", {
        0: "alarm call disabled", 1: "fault call disabled",
        2: "info call disabled", 8: "weak signal", 9: "SIM card fault",
        10: "provider not available", 11: "PREVIDIA-C-DIAL fault",
        15: "SIA fault over ethernet"}),
    22: ("Dialler icons", {}),
    23: ("PREVIDIA-C-COM module", {
        0: "ESPA 4.4.4 fault", 1: "EVAC fault", 2: "+24V RS485-1 fault",
        3: "+24V RS485-2 fault", 4: "ethernet processor missing",
        5: "EVAC disabled", 6: "Smart485In missing", 7: "WW loss",
        8: "WW running", 12: "configuration on first WW path",
        13: "configuration on second WW path", 14: "first WW path fault",
        15: "second WW path fault"}),
    25: ("Extinguishing module", {
        0: "disabled", 1: "automatic mode disabled", 2: "manual mode disabled",
        3: "EXTINGUISHING", 4: "pre-extinguishing", 5: "manual stop", 6: "automatic stop",
        7: "fault"}),
    49: ("Solenoid valve terminal (I/O 4)", {0: "open", 1: "short circuit"}),
    1000: ("Not shared over Hornet", {0: "re-arm panel"}),
}


class ModbusFout(Exception):
    """The panel returned a Modbus error code."""


class Lezer:
    FOUTEN = {1: "function not supported", 2: "address does not exist",
              3: "invalid count", 4: "error in the panel", 6: "panel busy",
              10: "gateway path not available", 11: "no answer from unit"}

    def __init__(self, ip, poort, unit, timeout):
        self.adres, self.unit, self.timeout = (ip, poort), unit, timeout
        self.sock, self.teller, self.timeouts = None, 0, 0

    def sluit(self):
        if self.sock:
            self.sock.close()
            self.sock = None

    def _ontvang(self, aantal):
        data = b""
        while len(data) < aantal:
            deel = self.sock.recv(aantal - len(data))
            if not deel:
                raise ConnectionError("the panel closed the connection")
            data += deel
        return data

    def lees(self, start, aantal):
        if self.sock is None:
            self.sock = socket.create_connection(self.adres, self.timeout)
        self.teller = (self.teller + 1) & 0xFFFF
        self.sock.sendall(struct.pack(">HHHBBHH", self.teller, 0, 6, self.unit,
                                      0x04, start, aantal))
        tid, proto, lengte, _ = struct.unpack(">HHHB", self._ontvang(7))
        if tid != self.teller or proto != 0 or not 3 <= lengte <= 254:
            raise ConnectionError("unexpected answer")
        pdu = self._ontvang(lengte - 1)
        if pdu[0] == 0x84:
            raise ModbusFout(self.FOUTEN.get(pdu[1], f"error code {pdu[1]}"))
        if pdu[0] != 0x04 or pdu[1] != aantal * 2 or len(pdu) != 2 + aantal * 2:
            raise ConnectionError("unexpected answer")
        return struct.unpack(f">{aantal}H", pdu[2:])

    def lees_blok(self, start, aantal, waarden, fouten):
        """Read a block; on an error, split it to find the failing register."""
        try:
            for i, w in enumerate(self.lees(start, aantal)):
                waarden[start + i] = w
            time.sleep(0.05)
            return
        except ModbusFout as e:
            reden = str(e)
        except OSError as e:
            self.sluit()
            self.timeouts += 1
            reden = "no answer" if isinstance(e, socket.timeout) else str(e)
        if aantal == 1 or self.timeouts >= MAX_TIMEOUTS:
            for r in range(start, start + aantal):
                fouten[r] = reden
            return
        helft = aantal // 2
        self.lees_blok(start, helft, waarden, fouten)
        self.lees_blok(start + helft, aantal - helft, waarden, fouten)

    def lees_alles(self):
        waarden, fouten = {}, {}
        self.timeouts = 0
        for eerste, laatste in BLOKKEN:
            for s in range(eerste, laatste + 1, MAX_PER_KEER):
                self.lees_blok(s, min(MAX_PER_KEER, laatste - s + 1), waarden, fouten)
        return waarden, fouten


def bits_naar_tekst(waarde, namen, aantal_bits):
    return [namen.get(b, f"bit {b} is on (unknown)")
            for b in range(aantal_bits) if waarde >> b & 1]


def ontleed(reg, waarde):
    if reg in SPECIAAL:
        naam, namen = SPECIAAL[reg]
        if reg == 0:
            teksten = bits_naar_tekst(waarde & 0x0FFF, namen, 16)
            if waarde >> 12:
                teksten.append(f"access level field = {waarde >> 12} (level 1-4)")
        elif reg == 22:
            teksten = [f"alarm icon = {waarde >> 8}, fault icon = {waarde & 255}"] if waarde else []
        else:
            teksten = bits_naar_tekst(waarde, namen, 16)
        return [(naam, teksten)]
    if 100 <= reg <= 599:
        n, soort, namen = (reg - 100) * 2 + 1, "Zone", ZONE
    elif 600 <= reg <= 719:
        n, soort, namen = (reg - 600) * 2 + 1, "Group", GROEP
    elif reg in (900, 901):
        n, soort, namen = (reg - 900) * 2 + 1, "I/O channel", PUNT
    elif 1001 <= reg <= 1120:
        n, soort, namen = (reg - 1001) * 2 + 1, "Loop 1 address", PUNT
    elif 1121 <= reg <= 1240:
        n, soort, namen = (reg - 1121) * 2 + 1, "Loop 2 address", PUNT
    elif reg == 932:
        return [("Relay output", bits_naar_tekst(waarde, RELAIS, 16))]
    else:
        return [(f"Register {reg} (not in the Compact table)",
                 [f"value 0x{waarde:04X}"] if waarde else [])]
    # Low byte = odd number, high byte = even number
    return [(f"{soort} {n}", bits_naar_tekst(waarde & 255, namen, 8)),
            (f"{soort} {n + 1}", bits_naar_tekst(waarde >> 8, namen, 8))]


def bereiken(regs):
    """[1,2,3,7] -> '1-3, 7'"""
    uit = []
    for r in sorted(regs):
        if uit and r == uit[-1][1] + 1:
            uit[-1][1] = r
        else:
            uit.append([r, r])
    return ", ".join(str(a) if a == b else f"{a}-{b}" for a, b in uit)


def toon(waarden, fouten):
    print("\n=== Not normal / active ===")
    iets = False
    for reg in sorted(waarden):
        for naam, teksten in ontleed(reg, waarden[reg]):
            if teksten:
                iets = True
                print(f"[{reg:>4}] {naam}: {', '.join(teksten)}")
    if not iets:
        print("Nothing, all registers that were read are 0.")
    print(f"\nRead: {len(waarden)} registers, of which "
          f"{sum(1 for w in waarden.values() if w)} not zero.")
    for reden in sorted(set(fouten.values())):
        print(f"Skipped ({reden}): {bereiken(r for r in fouten if fouten[r] == reden)}")


def schrijf_dump(pad, waarden, fouten):
    with open(pad, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["register", "hex", "decimal", "bits", "component", "meaning"])
        for reg in sorted({**waarden, **fouten}):
            if reg in fouten:
                w.writerow([reg, "", "", "", "", f"ERROR: {fouten[reg]}"])
                continue
            v = waarden[reg]
            for naam, teksten in ontleed(reg, v):
                w.writerow([reg, f"0x{v:04X}", v, f"{v >> 8:08b} {v & 255:08b}",
                            naam, ", ".join(teksten) or "normal"])


def volg(lezer, oud):
    print("\nNow showing every change. Stop with Ctrl+C.")
    while True:
        time.sleep(1)
        nieuw, _ = lezer.lees_alles()
        for reg in sorted(nieuw):
            if reg not in oud or nieuw[reg] == oud[reg]:
                continue
            for (naam, voor), (_, na) in zip(ontleed(reg, oud[reg]), ontleed(reg, nieuw[reg])):
                if voor != na:
                    print(f"{datetime.now():%H:%M:%S} [{reg:>4}] {naam}: "
                          f"{', '.join(voor) or 'normal'} -> {', '.join(na) or 'normal'}")
        oud.update(nieuw)


def main():
    p = argparse.ArgumentParser(description="Read a Previdia Compact over Modbus TCP (read only)")
    p.add_argument("--ip", required=True)
    p.add_argument("--port", "--poort", type=int, default=502)
    p.add_argument("--unit", type=int, default=1)
    p.add_argument("--timeout", type=float, default=3)
    p.add_argument("--follow", "--volg", action="store_true", help="keep showing changes live")
    a = p.parse_args()

    lezer = Lezer(a.ip, a.port, a.unit, a.timeout)
    print(f"Previdia at {a.ip}:{a.port}, unit {a.unit}, read only (function code 04)...")
    try:
        lezer.lees(0, 1)
    except ModbusFout as e:
        print(f"Note: register 0 returns a Modbus error ({e}). Trying the rest anyway.")
    except OSError as e:
        print(f"No answer from the panel: {e}")
        print("Check the cable, ping, the Modbus address in Studio, and close ModbusTCPTool "
              "(DISCONNECT) if it is still connected.")
        return 1
    try:
        waarden, fouten = lezer.lees_alles()
        toon(waarden, fouten)
        pad = f"previdia_dump_{datetime.now():%Y%m%d_%H%M%S}.csv"
        schrijf_dump(pad, waarden, fouten)
        print(f"Full dump: {pad} (opens in Excel)")
        if a.follow:
            volg(lezer, waarden)
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        lezer.sluit()
    return 0


if __name__ == "__main__":
    sys.exit(main())
