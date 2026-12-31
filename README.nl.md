# Inim Previdia voor Home Assistant

Leest een brandmeldcentrale van Inim uit in Home Assistant, via Modbus TCP op je eigen
netwerk. Geen cloud en geen extra software.

De koppeling **leest enkel**. Ze gebruikt alleen Modbus-functiecode 04 en kan niets op de
centrale wijzigen, resetten of uitschakelen.

> **Let op.** Dit is geen product van Inim en geen gecertificeerd onderdeel van een
> brandmeldinstallatie. Gebruik het om mee te kijken, nooit als vervanging van de
> doormelding, de bediening of het onderhoud van de centrale.

*[English](README.md)*

## Welke centrales

| Reeks | Stand |
|---|---|
| Previdia Micro | Enkel nagebootst getest |
| Previdia Compact (C050, C100, C200) | **C200: versie 1.0.0 getest op een echte centrale**, 1.1.0 op een nagebootste. C050 en C100: enkel nagebootst getest |
| Previdia Max | Enkel nagebootst getest |
| Previdia Ultra | Enkel nagebootst getest |

De letters achter het type maken voor deze koppeling meestal niets uit: S en L zijn de kleine
en grote kast, Z is met zoneleds, G en R zijn grijs en rood. Enkel **E** telt: dat is de
uitvoering met blussing.

Niet ondersteund: de bedieningspanelen PREVIDIA-C-REP (geen registers bekend),
en centrales die enkel via Hornet+ bereikbaar zijn (geef die een eigen Modbus-adres en voeg
ze apart toe; niet getest).

## Wat je nodig hebt

- Home Assistant 2026.10 of nieuwer.
- Een centrale met een netwerkaansluiting en een vast IP-adres.
- **Max en Ultra:** Modbus TCP werkt via de standaard netwerkpoort op de FPMCPU, de
  CPU-module met het display. Je hebt er geen IFMLAN-module voor nodig: die dient voor
  onder meer Inim Cloud, e-mail, SIA-IP en BACnet. Dit is nog niet
  op een echte Max of Ultra getest.
- In **Previdia/Studio**: een Modbus-adres voor de centrale. Open de programmatie van de
  centrale, klik op het display en dan op de knop voor het Modbus-adres. Staat er
  "No Address", dan antwoordt de centrale niet.

## Installeren

**Met de Marketplace** (Home Assistant 2026.11 of nieuwer): ga naar Instellingen > Marketplace,
zoek **Inim Previdia** en installeer de integratie. In Home Assistant 2026.10 zoek je ze in HACS.
De Marketplace is de opvolger van HACS en zit in Home Assistant zelf.

Vind je ze niet? Kies in de Marketplace *Toevoegen via link* (*Add from link*) en plak de link van
deze repo. Daarvoor moet je de Marketplace eerst aan je GitHub-account koppelen.

**Met de hand:** kopieer `custom_components/inim_previdia` naar
`/config/custom_components/inim_previdia` en herstart Home Assistant.

## Instellen

Ga naar Instellingen > Apparaten en diensten > Integratie toevoegen > **Inim Previdia**.

1. **Type en verbinding.** Je moet zelf kiezen welk model het is: Micro, Compact C050,
   C100 of C200, Max of Ultra. De integratie herkent dat niet vanzelf. Kies het juiste,
   want Micro, Compact en Max/Ultra zetten hun statussen op andere plaatsen: met een
   verkeerd model krijg je verkeerde statussen. Vul daarna het IP-adres, de poort (502) en
   het Modbus-adres (meestal 1) in. Per centrale voeg je de integratie één keer toe.
2. **Wat zit erin.** Je krijgt enkel de vragen die bij dat type passen. Overal vraagt hij
   welke zones en groepen je gebruikt. Daarnaast:

   | Onderdeel | Micro | Compact | Max/Ultra |
   |---|---|---|---|
   | Lussen | geen (conventionele lijnen) | C050, C100: 1. C200: 1 of 2 | 1 tot 16 |
   | Telefoonkiezer | C-DIAL | C-DIAL | IFMDIAL |
   | COM-module | C-COM | C-COM | |
   | Netwerkmodules | | | IFMLAN, IFMNET |
   | Blussing | 1 (type E) | 1 (type E) | tot 24 x IFMEXT |
   | Uitbreidingen | tot 4 x M-EXP | | |
   | In- en uitgangen | op de print en M-EXP | op de print | IFM16IO, IFM4IO, IFM4R |
   | Voedingen | SPS24x60G | | voedingsmodules |
   | Ledmodules | | | FPMLED |

   Een leeg vak betekent dat er voor dat type geen registers voor bekend zijn.

   **Gasdetectie** kan op alle brandcentrales, maar je ziet ze niet overal op dezelfde plaats:

   | Type | Waar zitten de gasmelders | Wat je ziet |
   |---|---|---|
   | Micro | klemmen (relais of 4-20 mA) | status van de klem, en de gemeten waarden als je dat aanvinkt |
   | Compact | adres op de lus | status van dat adres |
   | Max/Ultra | adres op de lus, of IFM4IO (4-20 mA) | status van dat adres of kanaal |

   Bij Compact en Max/Ultra geeft Modbus geen gemeten gaswaarden door. Het is niet
   bekend of een gasalarm er anders uitziet dan een brandalarm: dat is niet op een echte
   centrale getest.

3. **Melders per lus.** Vul per lus de adressen in die bestaan, bijvoorbeeld `1-40`.

Bij zones, groepen en adressen kan je `1-40`, `1-10, 15` of `alles` invullen. Laat je een
veld leeg, dan bestaat alles in Home Assistant maar staat het uit. De centrale zegt via
Modbus niet welke zones en adressen echt bestaan: een leeg adres ziet eruit als "Normaal".

**Later wijzigen:** *Configureren* voor zones, melders en modules. Menu met drie puntjes >
*Opnieuw configureren* voor het type of het IP-adres. Onderdelen die je weghaalt,
verdwijnen ook uit Home Assistant.

## Wat je krijgt

- **Status** van de centrale in één woord: Alarm, Vooralarm, Vroege waarschuwing, Storing,
  Uitgeschakeld of Normaal.
- **Aan/uit-statussen**: alarm, storing, batterij, aardfout, nachtmodus, lussen, modules,
  telefoonkiezer, blussing en verbinding. Welke je ziet, hangt af van het type.
- **Zones, groepen, melders, klemmen, in- en uitgangen**: elk met een eigen status.
- **Tellers**, zoals "Melders in storing", met de lijst in het attribuut `lijst`. Ze tellen
  ook zones en adressen mee die je niet ingevuld hebt.
- **32 timers**, standaard uit. Een timer is een tijdschema dat de installateur in de centrale
  programmeert, bijvoorbeeld om op vaste uren iets in te schakelen of te overbruggen. Je vindt
  ze op het scherm van de centrale onder "Timer". De sensor toont "Actief", "Uitgeschakeld" of
  "Normaal" (niet actief), uit registers 8 tot 11. Wat een timer doet, zegt Modbus niet.

### Voorbeeld: melding bij alarm

Pas de namen van de entiteiten en je gsm aan. Zet er geen `from: "off"` bij: was de
centrale net onbereikbaar, dan zou je het alarm missen.

```yaml
alias: Melding bij brandalarm
triggers:
  - trigger: state
    entity_id: binary_sensor.previdia_alarm
    to: "on"
actions:
  - action: notify.mobile_app_mijn_gsm
    data:
      title: Brandalarm
      message: >
        Zones: {{ state_attr('sensor.previdia_zones_in_alarm', 'lijst') | join(', ') }}
```

## Wat niet kan via Modbus

Meetwaarden van melders (rook, temperatuur, vervuiling), namen van zones en melders, en het
logboek. Bij gasdetectie op de Micro toont de koppeling ruwe waarden, omdat de
eenheid niet bekend is.

## Problemen

| Wat je ziet | Wat je kan nakijken |
|---|---|
| Geen antwoord | IP-adres, kabel, Modbus-adres in Previdia/Studio, en of er geen ander programma verbonden is |
| Modbus-fout | Modbus-adres en type centrale |
| Statussen kloppen niet | Het gekozen type: Micro, Compact en Max/Ultra hebben andere registers |
| Sommige onderdelen zijn niet beschikbaar | Het logboek van Home Assistant vermeldt welke registers de centrale niet kent |

Ruwe registers bekijken: menu met drie puntjes > *Diagnose downloaden*. Het IP-adres staat
daar niet in. De nummers van je zones en melders wel, dus deel het bestand niet zomaar.

## Los script voor de Compact

`previdia_read.py` leest een Previdia Compact uit zonder Home Assistant, en schrijft alles
naar een csv-bestand. Python 3.8 of nieuwer volstaat.

    python previdia_read.py --ip 192.0.2.10
    python previdia_read.py --ip 192.0.2.10 --follow

## Bijwerken van 1.0.0

Je bestaande centrale blijft werken als Compact C200, met al haar entiteiten. Open
*Configureren* om aan te geven wat er echt in zit. Heb je een C050 of C100, pas dan eerst
het type aan met *Opnieuw configureren*.

## Voor ontwikkelaars

    pip install -r requirements-test.txt
    pytest

De tests draaien tegen een nagebootste centrale. Klaagt pytest over `habluetooth`, installeer
dan met de `package_constraints.txt` van Home Assistant (`pip install -c ...`).

Zet geen IP-adressen, diagnoses of namen van gebouwen van klanten in deze repo.

## Licentie

MIT, zie [LICENSE](LICENSE). Inim en Previdia zijn namen van Inim Electronics. Dit project is
niet van Inim en heeft er geen band mee.
