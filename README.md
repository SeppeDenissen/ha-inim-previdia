# Inim Previdia for Home Assistant

Reads an Inim fire alarm panel into Home Assistant over Modbus TCP on your own network.
No cloud and no extra software. Available in English and Dutch.

*[Nederlandse versie](README.nl.md)*

The integration is **read only**. It uses Modbus function code 04 and cannot change, reset
or disable anything on the panel.

> **Note.** This is not an Inim product and not a certified part of a fire alarm system. Use
> it to keep an eye on things, never as a replacement for alarm transmission, the panel's own
> controls or maintenance.

## Supported panels

| Series | Status |
|---|---|
| Previdia Micro | Only tested against a simulator |
| Previdia Compact (C050, C100, C200) | **C200: version 1.0.0 tested on a real panel**, 1.1.0 on a simulator. C050 and C100: only tested against a simulator |
| Previdia Max | Only tested against a simulator |
| Previdia Ultra | Only tested against a simulator |

Most letters after the type make no difference here: S and L are the small and large cabinet,
Z means zone LEDs, G and R are grey and red. Only **E** matters: that is the version with
extinguishing.

Not supported: PREVIDIA-C-REP repeater panels (no known registers), and
panels that can only be reached through Hornet+ (give those their own Modbus address and add
them separately; not tested).

## Requirements

- Home Assistant 2026.10 or newer.
- A panel with a network connection and a fixed IP address.
- **Max and Ultra:** Modbus TCP uses the standard network port on the FPMCPU, the CPU module
  with the display. You do not need an IFMLAN module: that one is for things like Inim Cloud,
  email, SIA-IP and BACnet. This has not been tested
  on a real Max or Ultra yet.
- In **Previdia/Studio**: a Modbus address for the panel. Open the panel's configuration, click
  the display and then the button for the Modbus address. If it says "No Address", the panel
  does not answer.

## Installation

**Marketplace** (Home Assistant 2026.11 or newer): go to Settings > Marketplace, search for
**Inim Previdia** and install it. On Home Assistant 2026.10, search for it in HACS. The
Marketplace is the successor of HACS and is built into Home Assistant.

Can't find it? Choose *Add from link* in the Marketplace and paste the link to this repository.
For that, you need to link the Marketplace to your GitHub account first.

**Manual:** copy `custom_components/inim_previdia` to `/config/custom_components/inim_previdia`
and restart Home Assistant.

## Setup

Go to Settings > Devices & services > Add integration > **Inim Previdia**.

1. **Type and connection.** Select the panel type yourself: Micro, Compact C050, C100 or C200,
   Max or Ultra. It is not detected automatically. Micro, Compact and Max/Ultra store
   their statuses in different places, so a wrong type gives wrong statuses. Then enter the IP
   address, the port (502) and the Modbus address (usually 1). Add the integration once per
   panel.
2. **What is in it.** You only get the questions that apply to that type. You are always asked
   which zones and groups you use. In addition:

   | Component | Micro | Compact | Max/Ultra |
   |---|---|---|---|
   | Loops | none (conventional lines) | C050, C100: 1. C200: 1 or 2 | 1 to 16 |
   | Dialler | C-DIAL | C-DIAL | IFMDIAL |
   | COM module | C-COM | C-COM | |
   | Network modules | | | IFMLAN, IFMNET |
   | Extinguishing | 1 (type E) | 1 (type E) | up to 24 x IFMEXT |
   | Expansions | up to 4 x M-EXP | | |
   | Inputs and outputs | on the board and M-EXP | on the board | IFM16IO, IFM4IO, IFM4R |
   | Power supplies | SPS24x60G | | power supply modules |
   | LED modules | | | FPMLED |

   An empty cell means that there are no known registers for it on that type.

   **Gas detection** is possible on all fire panels, but it does not show up in the same place:

   | Type | Where the gas detectors are | What you see |
   |---|---|---|
   | Micro | terminals (relay or 4-20 mA) | status of the terminal, and the measured values if you enable them |
   | Compact | address on the loop | status of that address |
   | Max/Ultra | address on the loop, or IFM4IO (4-20 mA) | status of that address or channel |

   Compact and Max/Ultra do not send measured gas values over Modbus. It is not
   known whether a gas alarm looks different from a fire alarm: this has not been tested on a
   real panel.

3. **Detectors per loop.** For each loop, enter the addresses that exist, for example `1-40`.

For zones, groups and addresses you can enter `1-40`, `1-10, 15` or `all`. If you leave a field
empty, everything is created in Home Assistant but disabled. The panel does not tell over Modbus
which zones and addresses really exist: an empty address looks like "Normal".

**Changing it later:** use *Configure* for zones, detectors and modules. Use the three-dot menu >
*Reconfigure* for the type or the IP address. Components you remove also disappear from Home
Assistant.

## What you get

- **Status** of the panel in one word: Alarm, Pre-alarm, Early warning, Fault, Disabled or Normal.
- **On/off statuses**: alarm, fault, battery, earth fault, night mode, loops, modules, dialler,
  extinguishing and connection. Which ones you see depends on the type.
- **Zones, groups, detectors, terminals, inputs and outputs**: each with its own status.
- **Counters**, such as "Detectors in fault", with the list in the `lijst` attribute. They also
  count zones and addresses you did not enter.
- **32 timers**, disabled by default. A timer is a schedule the installer programs in the panel,
  for example to switch or bypass something at fixed times. You find them on the panel's display
  under "Timer". The sensor shows "Active", "Disabled" or "Normal" (not active). Modbus does not
  tell what a timer does.

### Status values in automations

Home Assistant shows the statuses in your own language, but automations and templates use the
internal Dutch values:

| Value | Meaning |
|---|---|
| `alarm` | Alarm |
| `vooralarm` | Pre-alarm |
| `vroege_waarschuwing` | Early warning |
| `storing` | Fault |
| `uitgeschakeld` | Disabled |
| `rook_uitgeschakeld` | Smoke detection disabled |
| `actief` | Active |
| `normaal` | Normal |

### Example: notification on alarm

Change the entity names and the phone to your own. Do not add `from: "off"`: if the panel was
just unreachable, you would miss the alarm.

```yaml
alias: Fire alarm notification
triggers:
  - trigger: state
    entity_id: binary_sensor.previdia_alarm
    to: "on"
actions:
  - action: notify.mobile_app_my_phone
    data:
      title: Fire alarm
      message: >
        Zones: {{ state_attr('sensor.previdia_zones_in_alarm', 'lijst') | join(', ') }}
```

## Not available over Modbus

Measured values of detectors (smoke, temperature, contamination), names of zones and detectors,
and the event log. For gas detection on the Micro the integration shows raw values, because the
unit is not known.

## Troubleshooting

| What you see | What to check |
|---|---|
| No answer | IP address, cable, Modbus address in Previdia/Studio, and that no other program is connected |
| Modbus error | Modbus address and panel type |
| Statuses are wrong | The selected type: Micro, Compact and Max/Ultra use different registers |
| Some components are unavailable | The Home Assistant log lists the registers the panel does not know |

To see the raw registers: three-dot menu > *Download diagnostics*. The file does not contain the
IP address. It does contain your zone and detector numbers, so be careful who you share it with.

## Standalone script for the Compact

`previdia_read.py` reads a Previdia Compact without Home Assistant and writes everything to a
CSV file. Python 3.8 or newer is enough.

    python previdia_read.py --ip 192.0.2.10
    python previdia_read.py --ip 192.0.2.10 --follow

## Upgrading from 1.0.0

Your existing panel keeps working as a Compact C200, with all its entities. Open *Configure* to
enter what is really in it. If you have a C050 or C100, change the type first with *Reconfigure*.

## Development

    pip install -r requirements-test.txt
    pytest

The tests run against a simulated panel. If pytest complains about `habluetooth`, install with
Home Assistant's own `package_constraints.txt` (`pip install -c ...`).

Do not put IP addresses, diagnostics or names of customer buildings in this
repository.

## License

MIT, see [LICENSE](LICENSE). Inim and Previdia are names of Inim Electronics. This project is not
made by or affiliated with Inim.
