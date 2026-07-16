# Solární ohřev — popis stavového automatu v2.0

## Stavy

### OFF (vypnuto)
Čerpadla jsou vypnutá. Kolektor neposkytuje využitelné teplo.
- relay1=0, relay8=0

### BOILER (ohřev bojleru)
Čerpadla jedou, teplo je vedeno do bojleru.
- relay1=1, relay8=1

### HEATUP (pauza — čekání na kolektor)
Čerpadla jsou vypnutá. Systém čeká, až se kolektor znovu ohřeje.
- relay1=0, relay8=0

### GROUND (přebytek do země)
Čerpadla jedou, přebytečné teplo je odváděno do zemního okruhu, aby se chránil bojler před přehřátím.
- relay1=1, relay8=0

---


## Přechody mezi stavy

### OFF (systém stojí) →

| Do stavu | Podmínka |
|----------|----------|
| BOILER | Kolektor je dostatečně horký (alespoň 70 °C nebo o 20 °C více než bojler) a bojler ještě není plný (pod 60 °C) |
| GROUND | Bojler je již plně nabitý (60 °C a více) a kolektor má alespoň 30 °C |

### BOILER (ohřívá bojler) →

| Do stavu | Podmínka |
|----------|----------|
| GROUND | Bojler dosáhl maximální teploty (přes 60 °C) — přepíná se okamžitě bez čekání |
| HEATUP | Čerpadla jedou déle než 2 minuty a rozdíl teplot kolektoru a bojleru klesl pod 10 °C — kolektor se vyčerpal |

### HEATUP (ohřívá vodu v kolektoru při vypnutém oběhu) →

| Do stavu | Podmínka |
|----------|----------|
| BOILER | Kolektor se znovu ohřál (alespoň 70 °C nebo o 20 °C více než bojler) a bojler ještě není plný |
| GROUND | Bojler se mezitím naplnil (60 °C a více) a kolektor má alespoň 30 °C |
| GROUND | Čekání na ohřev kolektoru trvá déle než 25 minut — kolektor se nestačil ohřát, teplo se odvede do země |
| OFF | Kolektor vychladl pod 30 °C — není co využívat |

### GROUND (ohříváme Zemi) →

| Do stavu | Podmínka |
|----------|----------|
| HEATUP | Systém chladil alespoň 15 minut, voda ve zpátečce ze země je teplejší než 17 °C a bojler má stále rezervu (pod 58 °C) — lze zkusit znovu ohřívat |
| OFF | Kolektor vychladl pod 30 °C — není co využívat |

---

## Zvláštní situace

| Situace | Výsledek |
|---------|----------|
| Chyba čtení senzoru | → GROUND *(bezpečné selhání — čerpadla jedou do země)* |
| Neznámý stav | → OFF *(reset)* |

---

## Prahové hodnoty

| Parametr | Hodnota | Popis |
|----------|---------|-------|
| Minimální gradient pro start | 15 °C | Kolektor musí být o tolik teplejší než bojler, aby se spustilo čerpání |
| Gradient pro pauzu | 10 °C | Při poklesu rozdílu pod tuto hodnotu se čerpání pozastaví |
| Minimální teplota kolektoru | 30 °C | Pod touto teplotou není kolektor vůbec využitelný |
| Maximum bojleru | 60 °C | Nad touto teplotou se přepíná do zemního okruhu |
| Návrat k ohřevu bojleru | 58 °C | Pod touto teplotou se ze zemního okruhu vrací ohřev bojleru |
| Stabilizace čerpadel | 2 min | Po startu čerpadel se čeká tuto dobu, než se vyhodnotí gradient |
| Minimální teplota pro návrat z pauzy | 70 °C | Absolutní teplota kolektoru nutná pro opětovný start |
| Maximální doba pauzy | 25 min | Pokud se kolektor neohřeje za tuto dobu, přepíná se do zemního okruhu |
