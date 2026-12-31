"""Minimal Modbus TCP reader. Read only: function code 04 is hardcoded."""

from __future__ import annotations

import asyncio
import struct

LEES_INPUT_REGISTERS = 0x04
MAX_PER_KEER = 125


class ModbusFout(Exception):
    def __init__(self, code: int) -> None:
        super().__init__(f"exception code {code}")
        # 5 = acknowledge, 6 = busy: says nothing about the address
        self.tijdelijk = code in (5, 6)


class GeenVerbinding(Exception):
    """No answer, or an invalid one."""


class PrevidiaLezer:
    def __init__(self, host: str, poort: int, unit: int, timeout: float = 4) -> None:
        self._host, self._poort, self._unit = host, poort, unit
        self._timeout = timeout
        self._reader: asyncio.StreamReader | None = None
        self._writer: asyncio.StreamWriter | None = None
        self._teller = 0
        self._slot = asyncio.Lock()

    async def sluit(self) -> None:
        writer, self._reader, self._writer = self._writer, None, None
        if writer is not None:
            writer.close()
            try:
                async with asyncio.timeout(2):
                    await writer.wait_closed()
            except (OSError, TimeoutError):
                pass

    async def lees(self, start: int, aantal: int) -> tuple[int, ...]:
        if not 1 <= aantal <= MAX_PER_KEER:
            raise ValueError("1 to 125 registers per request")
        async with self._slot:
            bestond = self._writer is not None
            try:
                return await self._probeer(start, aantal)
            except GeenVerbinding:
                if not bestond:
                    raise
            # The panel may have dropped an idle connection: retry once on a new one
            return await self._probeer(start, aantal)

    async def _probeer(self, start: int, aantal: int) -> tuple[int, ...]:
        klaar = False
        try:
            async with asyncio.timeout(self._timeout):
                waarden = await self._vraag(start, aantal)
            klaar = True
            return waarden
        except ModbusFout:
            klaar = True
            raise
        except (OSError, TimeoutError, asyncio.IncompleteReadError) as fout:
            raise GeenVerbinding(str(fout) or "no answer") from fout
        finally:
            # Also on cancellation: never continue on a partially read answer
            if not klaar:
                await self.sluit()

    async def _vraag(self, start: int, aantal: int) -> tuple[int, ...]:
        if self._writer is None:
            self._reader, self._writer = await asyncio.open_connection(
                self._host, self._poort
            )
        self._teller = (self._teller + 1) & 0xFFFF
        self._writer.write(
            struct.pack(
                ">HHHBBHH",
                self._teller,
                0,
                6,
                self._unit,
                LEES_INPUT_REGISTERS,
                start,
                aantal,
            )
        )
        await self._writer.drain()
        kop = await self._reader.readexactly(7)
        teller, protocol, lengte, _unit = struct.unpack(">HHHB", kop)
        if teller != self._teller or protocol != 0 or not 3 <= lengte <= 254:
            raise GeenVerbinding("unexpected answer")
        pdu = await self._reader.readexactly(lengte - 1)
        if pdu[0] == LEES_INPUT_REGISTERS | 0x80:
            raise ModbusFout(pdu[1])
        if (
            pdu[0] != LEES_INPUT_REGISTERS
            or pdu[1] != aantal * 2
            or len(pdu) != 2 + aantal * 2
        ):
            raise GeenVerbinding("unexpected answer")
        return struct.unpack(f">{aantal}H", pdu[2:])
