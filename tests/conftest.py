"""Simulated panel that answers Modbus function code 04."""

import asyncio
import struct

import pytest
import pytest_socket


class NepCentrale:
    def __init__(self) -> None:
        self.registers: dict[int, int] = {}
        self.onbekend: set[int] = set()  # start registers that return an error code
        self.foutcode = 2
        self.functiecodes: set[int] = set()
        self.gevraagd: set[int] = set()
        self.poort = 0
        self._server: asyncio.Server | None = None
        self._writers: list[asyncio.StreamWriter] = []

    async def start(self) -> None:
        self._server = await asyncio.start_server(self._klant, "127.0.0.1", self.poort)
        self.poort = self._server.sockets[0].getsockname()[1]

    def verbreek(self) -> None:
        for writer in self._writers:
            writer.close()
        self._writers.clear()

    async def stop(self) -> None:
        if self._server:
            self._server.close()
            self._server = None
        self.verbreek()

    async def _klant(self, reader, writer) -> None:
        self._writers.append(writer)
        try:
            while True:
                teller, _, _, unit, code, start, aantal = struct.unpack(
                    ">HHHBBHH", await reader.readexactly(12)
                )
                self.functiecodes.add(code)
                self.gevraagd.add(start)
                if start in self.onbekend:
                    pdu = bytes([code | 0x80, self.foutcode])
                else:
                    waarden = [self.registers.get(start + i, 0) for i in range(aantal)]
                    pdu = struct.pack(f">BB{aantal}H", code, aantal * 2, *waarden)
                writer.write(struct.pack(">HHHB", teller, 0, len(pdu) + 1, unit) + pdu)
                await writer.drain()
        except (asyncio.IncompleteReadError, OSError):
            pass
        finally:
            writer.close()


@pytest.fixture(autouse=True)
def eigen_integratie(enable_custom_integrations):
    """Let Home Assistant load custom_components."""


@pytest.fixture
async def centrale(socket_enabled):
    pytest_socket.socket_allow_hosts(["127.0.0.1"])
    nep = NepCentrale()
    await nep.start()
    yield nep
    await nep.stop()
