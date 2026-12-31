from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant

from .coordinator import PrevidiaEntry


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: PrevidiaEntry
) -> dict[str, Any]:
    coordinator = entry.runtime_data
    data = coordinator.data or {}
    return {
        "model": coordinator.installatie.model.naam,
        "options": dict(entry.options),
        "last_read_ok": coordinator.last_update_success,
        "registers_read": len(data),
        "unsupported_blocks": sorted(
            f"{s}-{s + n - 1}" for s, n in coordinator.niet_ondersteund
        ),
        "nonzero_registers": {str(r): f"0x{w:04X}" for r, w in data.items() if w},
    }
