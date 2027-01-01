<!-- =============================================================================
URTC-FLASHER
Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
GPL-3.0-or-later - see LICENSE
============================================================================= -->

<p align="center">
  <img src="/images/URTC_FLASHER_BANNER.svg" alt="URTC Flasher Logo" width="100%">
</p>

# URTC Flasher (Windows / Linux)

<p align="center">
  <a href="README.md">🇺🇸 English</a> |
  <a href="README_spa.md">🇪🇸 Español</a> |
  <a href="README_fra.md">🇫🇷 Français</a> |
  🇮🇹 <b>Italiano</b> |
  <a href="README_deu.md">🇩🇪 Deutsch</a> |
  <a href="README_zho.md">🇨🇳 简体中文</a> |
  <a href="README_jpn.md">🇯🇵 日本語</a> |
  <a href="README_por.md">🇵🇹 Português</a>
</p>

### Aggiorna il firmware di una scheda URTC via CAN (CAN-OTA) e programma l'intero chip via SWD/JTAG, su Windows e Linux

<p align="center">
  <img src="https://img.shields.io/badge/Licenza-GPL%203.0-blue.svg" alt="GPL 3.0 or later">
  <img src="https://img.shields.io/badge/Linguaggio-Python-3776AB.svg" alt="Python">
  <img src="https://img.shields.io/badge/UI-Qt%20Quick-38d4e6.svg" alt="Qt Quick">
  <img src="https://img.shields.io/badge/Tests-1387-2ea44f.svg" alt="Tests">
  <img src="https://img.shields.io/badge/Protocollo-CAN--OTA-orange.svg" alt="CAN-OTA">
</p>

---

**Verifica di onestà - cosa funziona davvero oggi:** `tests/` contiene 89 file pytest (1387 test: tutti superati; 110 di essi saltati senza PySide6) - il protocollo CAN-OTA contro un vero trasporto `MockCAN` (`flasher_transports.py`) che riproduce un'intera sequenza di bootloader simulato (avvio/cancellazione/ricezione, dati di pagina + PAGE_ACK, frame del record di firma, fine aggiornamento con un vero successo o uno specifico `VERIFY_FAIL_REASON`), le regole di firma (firma pubblicata inviata senza alcuna chiave, immagine non firmata rifiutata, sha256 del manifest non corrispondente rifiutato prima di qualsiasi traffico sul bus), i controlli di integrità dell'immagine e la cartella `firmware/` inclusa rispetto ai suoi manifest. GitHub Actions (`.github/workflows/ci.yml`) esegue questa suite a ogni push, e `tools/build_test.py` la esegue in `build-test.sh`/`.bat`. Esegue anche `ruff check` e `python -m mypy` (un controllo dei tipi del programma e delle copie del codice condiviso). I tre script `verify_qt_*.py` nella radice sono veri controlli end-to-end fuori da pytest (richiedono un vero ciclo di eventi Qt; si eseguono con `QT_QPA_PLATFORM=offscreen python verify_qt_*.py`); `verify_qt_swd_full_chip_flash.py` costruisce solo i comandi `PyOCDCLI`/`CubeProgrammerCLI` con `dry_run=True`. Niente di tutto ciò è stato eseguito su una scheda reale in questo ambiente. Vedi `CHANGELOG.md` per cosa è stato effettivamente rilasciato. Il bootloader simulato (`MockCAN`) è solo un modello scritto dalla descrizione del protocollo: riproduce gli ACK di pagina, l'ultima pagina parziale e i frame di lettura, ma non è il vero bootloader, quindi una serie di test verdi non sostituisce una prova su una scheda reale (l'immagine ufficiale da 73476 byte non si poteva installare e l'ultimo frame di un backup andava perso mentre i test passavano, proprio perché la simulazione era più indulgente del vero bootloader).

---

> **Stato di sicurezza (safety e security):** questo ecosistema non è un sistema di sicurezza certificato e non esiste ancora alcuna scheda URTC assemblata. Il bootloader della scheda principale verifica un record Ed25519 dell'immagine (`<immagine>.imgsig`) rispetto a una tabella di chiavi pubbliche e non custodisce alcun segreto, e quello dello slave di espansione controlla un semplice SHA-256 e installa solo un'immagine che la scheda principale conferma; la tabella della build ufficiale contiene le chiavi pubbliche di firma delle immagini delle release, e una build di banco si fida di una chiave pubblica di sviluppo, quindi chiunque può produrre un'immagine che un bootloader del genere accetta; nulla è stato trasmesso a una scheda reale. Leggi la [base di sicurezza](https://github.com/JuanenRac/URTC-DOCS/blob/main/docs/SECURITY_BASELINE.md) e il [modello delle minacce](https://github.com/JuanenRac/URTC-DOCS/blob/main/docs/THREAT_MODEL.md) prima di fidarti di qualsiasi affermazione qui per la sicurezza di una persona.

## 📋 In breve

| | |
|---|---|
| Versione | `0.6.9` |
| Maturità | Funzionale |
| Test | 1387 (`python -m pytest tests -q`) |
| Tecnologia | Python / PySide6 / Qt Quick / CAN-OTA / SWD/JTAG |
| Destinazione | Il PC di chi lo usa |
| Su hardware reale | Provato al banco con una scheda reale via USB-CAN; le modifiche successive sono provate solo con test double o un simulatore |

**Vai a:** [Panoramica](#-panoramica) · [Architettura](#-architettura) · [Funzionalità](#-funzionalità) · [Sicurezza](#-sicurezza-e-protezione) · [Interfacce](#-interfacce) · [Configurazione](#-configurazione) · [Avvio rapido](#-avvio-rapido) · [Test](#-test) · [Struttura](#-struttura-del-repository) · [Correlati](#-progetti-correlati)

<!-- urtc-section:status_flasher -->
## 🚦 Stato del progetto

🟢 fatto e verificato · 🟡 funziona, con limiti noti · 🟠 a metà o non verificato · 🔴 non fatto o non funzionante. Nulla è verde se non ha mai girato su hardware reale.

| Parte | Stato | Ciò che il repository può dimostrare |
| --- | :---: | --- |
| Software | 🟡 | Funziona su un PC e contro il simulatore; provato al banco con una scheda reale. |
| Interfaccia | 🟡 | La finestra funziona; provata al banco con un adattatore e una scheda reali, le ultime modifiche solo contro una simulata. |
| Test | 🟢 | La suite di test passa nella CI a ogni push. |
| Hardware reale | 🟡 | Provato al banco con una scheda reale; non è in uso quotidiano e le ultime modifiche non sono state ripetute su di essa. |
| Sicurezza | 🟡 | Le versioni sono firmate con Ed25519 e verificate prima dell'uso; la gestione delle chiavi non è stata rivista da nessun altro. |
| Lingue e accessibilità | 🟡 | L'interfaccia e la sua guida sono in otto lingue; l'uso con tastiera e screen reader non è stato provato |
| Documentazione | 🟡 | README in otto lingue e documenti di riferimento; le traduzioni non sono state riviste da madrelingua. |

<!-- /urtc-section:status_flasher -->

## 🎯 Panoramica

Un piccolo strumento GUI multipiattaforma per aggiornare il firmware
della scheda URTC via bus CAN. Implementa esattamente il protocollo del
bootloader di `docs/CANBUS.TXT` (nel repository gemello [URTC](https://github.com/JuanenRac/URTC) rispetto al quale questo strumento è implementato - vedi «Progetti correlati» verso la fine di questo documento; ogni altro riferimento a `docs/*.TXT` in questo README punta lì): la verifica dell'HardwareID, il record Ed25519 dell'immagine, il flusso di aggiornamento con slot di backup a immagine
dorata, il progresso in tempo reale tramite i messaggi di heartbeat del
bootloader, e un'interrogazione di versione (identifica se
l'applicazione *o* il bootloader di questa scheda si annuncia via CAN)
così puoi vedere cosa è attualmente installato prima di decidere cosa
flashare.

**Cerca aggiornamenti.** Il pulsante «Cerca aggiornamenti» interroga GitHub una volta sull'ultima release e propone il download solo se contiene un pacchetto per questo sistema più recente della versione installata. Il pacchetto è accettato solo se SHA-256 e firma Ed25519 (la chiave delle release, fissata nel programma) sono validi; viene installato solo dopo la tua conferma, mai durante un trasferimento, e la versione precedente è conservata per tornare indietro (e ripristinata da sola se la nuova non si avvia). Nulla viene mai controllato o installato da solo: il controllo all'avvio è un'opzione, spenta per impostazione predefinita, e la conferma si disattiva solo nella stessa finestra dopo un avviso.

Due modi per parlare con la scheda, entrambi usando lo stesso protocollo
sottostante:

- **Seriale / SLCAN** — funziona su Windows e Linux. Serve un adattatore
  USB-CAN con firmware SLCAN, collegato come porta seriale virtuale.
  - Senza adattatore né hardware, una scheda virtuale prende il suo posto: esegui `python -m urtc_can.virtual_board`, indica il suo indirizzo nella variabile d'ambiente `URTC_VIRTUAL_PORT` (per esempio `socket://127.0.0.1:7777`) prima di avviare il programma, oppure passalo a `--port` da riga di comando. Compare nell'elenco delle porte e risponde come una scheda, applicazione e bootloader.
- **SocketCAN** — **solo Linux**, e mostrato solo nell'interfaccia dello
  strumento su Linux. Parla direttamente con un'interfaccia di rete del
  kernel `can0`/`slcan0`. Se il tuo adattatore esegue già firmware
  `gs_usb`/candleLight (la maggior parte delle schede CANable lo fa di
  fabbrica), questo percorso **non richiede alcun reflash
  dell'adattatore** — il driver nativo di Linux lo gestisce
  direttamente.

## 🧩 Ruolo in URTC

URTC-FLASHER è il programma che mette il firmware su una scheda URTC. Parla il protocollo del bootloader di URTC (`docs/CANBUS.TXT` di quel repository) tramite un adattatore USB-CAN, come porta seriale SLCAN o come SocketCAN su Linux: il controllo dell'HardwareID, il record Ed25519 dell'immagine, il flusso golden-image con slot di backup e una richiesta di versione per vedere che cosa è installato prima di decidere che cosa flashare. Per una scheda senza bootloader funzionante, o per programmare l'intero chip, prepara i comandi SWD/JTAG per pyOCD o STM32CubeProgrammer. È il compagno di aggiornamento di URTC-TESTER, ne condivide il codice CAN tramite URTC-COMMON, e URTC-UPDATER può passargli un'immagine firmware di cui è già stata verificata la firma di release.

## 🏛️ Architettura

<p align="center">
  <img src="images/architecture.svg" alt="Architettura di URTC-FLASHER: chi lo usa, che cosa contiene e da che cosa dipende" width="100%">
</p>

Come si incastrano le parti di questo repository: chi lo usa, che cosa contiene e da che cosa dipende. L'immagine è disegnata da `docs/architecture.json` e verificata rispetto al codice.

<!-- urtc-section:updates -->
### Come si aggiorna

Questo programma può cercare una versione più recente di sé stesso: il pulsante «Cerca aggiornamenti» interroga GitHub una volta e propone un pacchetto firmato solo se è per il tuo sistema e più recente. Nulla viene controllato o installato da solo a meno che tu non attivi il controllo, e un aggiornamento richiede la tua conferma. Il pacchetto deve corrispondere al suo SHA-256 e alla firma della chiave delle release fissata nel programma; la versione precedente viene conservata e ripristinata da sola se la nuova non si avvia. `urtc-updater --cli package list|check|install|rollback` fa lo stesso da riga di comando per il flasher e il tester, e `install --file` funziona senza rete.
<!-- /urtc-section:updates -->

<!-- urtc-section:screenshots -->
## 🖼️ Schermate

Catturate su un banco di prova con dati di esempio inventati e senza alcuna installazione reale dietro.

<p align="center">
  <img src="images/screenshots/deck.png" alt="Finestra principale" width="100%">
</p>

<p align="center"><em>La finestra all'apertura: la connessione, l'inventario dei firmware, i quattro punti di controllo di un aggiornamento CAN-OTA e la configurazione del dispositivo.</em></p>

<p align="center">
  <img src="images/screenshots/heads.png" alt="Teste utensile sul bus" width="100%">
</p>

<p align="center"><em>Teste utensile sul bus: un bus modellato con sei teste, una per ogni stato possibile (selezionata, conflitto di indirizzo, guasto memorizzato, nel bootloader, persa e pronta).</em></p>

<p align="center">
  <img src="images/screenshots/history.png" alt="Cronologia" width="100%">
</p>

<p align="center"><em>La finestra della cronologia: tutti i record che i programmi hanno scritto per ogni scheda, il più recente per primo, ciascuno verificato a sé, con una colonna Firma che dice se è firmato, con quale delle tue chiavi, o se non è valido.</em></p>

<p align="center">
  <img src="images/screenshots/updates.png" alt="Cerca aggiornamenti" width="100%">
</p>

<p align="center"><em>La finestra degli aggiornamenti: un pacchetto firmato più recente viene installato solo dopo la tua conferma.</em></p>
<!-- /urtc-section:screenshots -->

## ✨ Funzionalità

### Controllare cosa è attualmente installato

> Nella console Qt Quick le porte di entrambi i trasporti (adattatori seriali e, su Linux, interfacce SocketCAN) sono in un'unica lista, e le interrogazioni di questa sezione le fa **LEGGI STATO SCHEDA**, che chiede in una volta versione, contatori di errore CAN, tipo di scheda di espansione, variante MLX9064x e info della periferica e li mostra nel pannello STATO SCHEDA. I salvataggi della sezione di configurazione del dispositivo scrivono i valori.

Se sei su Linux e SocketCAN è disponibile, vedrai una scelta di
**Trasporto** in alto - scegli Seriale/SLCAN o SocketCAN prima di
connettere. Su Windows questa riga non appare affatto; Seriale/SLCAN è
l'unica opzione.

Clicca **Connetti**, e lo strumento chiede automaticamente alla scheda
cosa sta eseguendo attualmente (CAN ID `0x7F8` → `0x7F9` - vedi
`docs/CANBUS.TXT`). Questo funziona sia che la scheda stia eseguendo
normalmente la sua applicazione *sia* che si trovi nel bootloader, quindi
non serve provocare un reset solo per scoprirlo. Clicca **Interroga**
in qualsiasi momento dopo per ricontrollare (utile subito dopo che un
flash è completato, per confermare che la nuova versione sia
effettivamente stata applicata).

**Quando è il bootloader stesso a rispondere** (scheda ferma nel
bootloader, non in esecuzione della sua applicazione), riporta anche la
propria versione - una cosa separata dalla versione dell'applicazione
installata, tracciata tramite il proprio `BOOTLOADER_VERSION_MAJOR/
MINOR/PATCH` in `bootloader_common.h` e inviata come secondo frame (`0x7FA`)
proprio accanto a `0x7F9`. L'applicazione in esecuzione non invia mai
questo - non ha modo di sapere la versione di un bootloader attualmente
flashato se non chiedendolo al bootloader stesso, quindi questo appare
solo quando la scheda è effettivamente lì (subito dopo `0x7F0`, o a un
avvio nuovo prima che salti all'applicazione).

**Il numero di patch.** Una scheda con firmware 0.3.5 o successivo invia
anche il numero di patch dell'applicazione installata (frame `0x7E9`,
subito dopo `0x7F9`), quindi la finestra e il registro mostrano il
`maggiore.minore.patch` completo (per esempio `v0.3.5`) invece di
`maggiore.minore`; la patch di un'immagine è la terza parte della
versione nel suo manifest. Prima di un aggiornamento il registro mostra
`installata -> nuova` in questa forma, e la patch entra nell'avviso
«più vecchia dell'installata» solo quando entrambi i lati ne hanno una.
Una scheda precedente alla patch risponde senza di essa e viene mostrata
esattamente come prima. Quando il bootloader annuncia (flag nello stesso frame) di leggere la patch, il frame di fine aggiornamento la porta nel
byte alto del campo minore; qualsiasi altro bootloader, e qualsiasi
immagine senza patch, ricevono il frame a due numeri invariato. La
risposta di versione dello slave di espansione (`0x218`) ha la stessa
estensione facoltativa. Segue la descrizione del protocollo ed è
verificato solo con il simulatore; non è stato provato su una scheda
reale.

Cosa vedrai:

- **`v0.2 (application, HardwareID 0x0303CC01)`** - caso normale,
  applicazione in esecuzione, tutto corrisponde.
- **`Bootloader running, no valid firmware currently installed,
  bootloader v0.1.2`** - la scheda è bloccata nel bootloader senza
  niente a cui saltare (chip vuoto, o ogni controllo sullo slot
  principale è fallito). Questa è esattamente la situazione per cui
  esiste questo strumento - flashala. La versione di bootloader
  mostrata qui è quella del bootloader stesso, senza relazione con
  qualsiasi versione di applicazione che abbia fallito i suoi controlli.
- **`⚠ HardwareID mismatch!`** mostrato in rosso - qualcosa ha risposto,
  ma il suo HardwareID non corrisponde a ciò che si aspetta questo
  strumento. Non flashare senza prima capire perché; il bootloader
  rifiuterebbe comunque l'aggiornamento, ma una discrepanza qui può
  anche significare che stai puntando alla scheda sbagliata del tutto.
- **Nessuna risposta** (rosso) - scheda non risponde, velocità del bus sbagliata,
  o non effettivamente collegata. Controlla la connessione fisica e, sul
  percorso SocketCAN, che l'interfaccia sia effettivamente attiva
  (`ip link show`).

**Scheda di espansione:** un menu a tendina separato e una coppia
Interroga/Salva, subito sotto il controllo versione. Legge e imposta
quale delle 7 configurazioni possibili di `CONN_EXPANSION` (nessuna, o
una delle 6 varianti reali - vedi `EXPANSION.TXT`) è fisicamente
installata, via CAN (`0x1A0`/`0x1A1`). Non c'è modo elettrico per la
scheda di rilevarlo da sola, quindi va detto - questo vive qui (non solo
in `URTC Tester`) poiché è un passo di configurazione hardware una
tantum fatto più naturalmente insieme a un aggiornamento firmware.
**Salva** chiede prima conferma, poiché questo persiste tra i cicli di
accensione finché non viene esplicitamente cambiato di nuovo.

**Variante sensore MLX9064x:** stessa forma del controllo scheda di
espansione sopra - un menu a tendina e una coppia Interroga/Salva che
legge/imposta quale dei 3 sensori termici della famiglia MLX9064x (o
nessuno) è effettivamente installato, via CAN (`0x1A6`/`0x1A7` - vedi
`CANBUS.TXT`). Rilevante solo quando la scheda di espansione sopra è
configurata come variante Advanced o Basic+MLX9064x; il firmware
proprio della scheda ignora completamente questa impostazione su
qualsiasi altro tipo di scheda di espansione. "Nessuno installato" (il
valore predefinito sicuro) deliberatamente non ricade nell'assumere
MLX90640 - una scheda con un MLX90640 reale collegato necessita che
questo venga impostato esplicitamente, una volta, allo stesso modo in
cui il tipo di scheda di espansione stesso già richiede.

### Flashare

1. **Connetti**: scegli Seriale/SLCAN o SocketCAN (solo Linux), poi la
   porta/interfaccia, poi clicca Connetti. Per Seriale/SLCAN questo apre
   il canale CAN a 1 Mbit/s (la velocità di bus fissa di URTC); per
   SocketCAN si presume che l'interfaccia sia già a quella velocità
   (passo 1 sopra) - questo strumento non la imposta. In entrambi i
   casi, la versione attuale viene interrogata automaticamente - vedi
   sezione 4 sopra.
2. **Scegli una destinazione di flash**: "Questa scheda (principale)" o
   "Slave di espansione" - predefinito sulla scheda principale, il caso
   di gran lunga più comune. L'opzione slave raggiunge qualcosa solo su
   una variante di scheda di espansione Advanced (TMC2209+STM32F303CBT6
   o TMC5160A+STM32F303CBT6) - l'aggiornamento viene inoltrato tramite
   il bridge I2C proprio della scheda principale verso il chip slave (i
   propri `0x210`-`0x219` di `CANBUS.TXT`), non una connessione fisica
   separata. "Cancella F-RAM prima di flashare" (passo 4 sotto) si
   disabilita automaticamente selezionando Slave - il chip slave non ha
   F-RAM propria da cancellare.
3. **Seleziona firmware**: scegli dalla lista rilevata, o Sfoglia - vedi
   sezione 3 sopra per sapere esattamente come funzionano rilevamento e
   validazione.
4. **Flasha**:
   - Lascia spuntato "La scheda sta attualmente eseguendo l'applicazione"
     se la scheda è accesa e funziona normalmente - lo strumento invia
     prima il trigger a payload magico `0x7F0` (o `0x210`, inoltrato
     allo slave, se Slave è la destinazione selezionata), che spegne in
     sicurezza ogni attuatore prima di resettare verso il bootloader.
   - Deseleziona se la scheda è già nel bootloader (subito dopo un
     flash JTAG nuovo, o se il controllo versione sopra ha mostrato
     "no valid firmware currently installed").
   - Clicca **Flasha Firmware** e conferma - il dialogo di conferma
     indica quale destinazione stai per flashare, quindi verifica che
     corrisponda a ciò che intendevi realmente selezionare. Il registro
     mostra ogni passo del protocollo; la barra di progresso segue il
     progresso di scrittura pagina per pagina durante il trasferimento,
     poi il progresso di copia durante la copia finale da backup a
     principale.

Se la verifica fallisce in qualsiasi punto (discrepanza CRC32, firma, o
HardwareID), lo slot principale del bootloader non viene mai toccato -
la scheda continua a eseguire il firmware che aveva già. È sempre sicuro
semplicemente riprovare.

**Backup Firmware (CAN)**: legge il firmware attualmente installato
tramite il bus, invariato, e lo salva come file `.bin` - l'equivalente
CAN della funzione SWD "back up entire flash before erasing" (sezione 6
sotto), per lo stesso motivo. Vale la pena farlo prima di qualsiasi
aggiornamento, specialmente prima di un downgrade deliberato (sotto),
poiché è l'unico modo per recuperare i byte esatti di oggi in seguito se
non hai più il file che li ha generati. Solo scheda principale, e solo
mentre la scheda è effettivamente nel bootloader - richiede un
bootloader che implementi `0x7FE`/`0x7FF` (vedi `docs/CANBUS.TXT`); uno
datato semplicemente non risponde mai, mostrato come un chiaro timeout
invece di un file silenziosamente vuoto. In pratica la copia funziona su una scheda senza applicazione valida o rimasta a metà di un aggiornamento: con un'applicazione valida il bootloader vi salta circa 600 ms dopo il reset, a meno che arrivi un frame di avvio aggiornamento (`0x7F1`), e questo strumento non ha alcun pulsante che tenga il bootloader in attesa (servirebbe una modifica del bootloader). Per una scheda che funziona normalmente, fai il backup della flash via SWD/JTAG (sezione 6).

**Indicazioni su versione e firma**: prima del trasferimento lo strumento chiede alla scheda cosa è installato e registra "installata vX.Y -> nuova vA.B"; se la nuova versione è più vecchia, avverte che il bootloader la rifiuterà se il downgrade non è consentito e suggerisce di fare prima un backup. Un'immagine il cui manifest dichiara di essere firmata con la chiave di sviluppo PUBBLICA (una build da banco; una release ufficiale non è firmata così) mostra un avviso rosso sotto il nome del file; imposta `"require_production_signature": true` in `urtc_config.json` per rifiutare del tutto tali immagini. Un bootloader che pubblica l'impronta della chiave di firma che accetta viene confrontato con il `signing_key_id` del manifesto dell'immagine prima del trasferimento: una differenza viene registrata (`"key_id_precheck": "warn"`, il valore predefinito), rifiutata (`"refuse"`) o non controllata (`"off"`) in `urtc_config.json`; un bootloader o un manifesto senza impronta non è mai una differenza. Provato solo con un bootloader simulato. Quando la scheda risponde dal bootloader senza firmware valido, viene selezionata l'immagine ufficiale più recente della scheda principale trovata in `firmware/`, perché tu la controlli e la scriva. Dopo ogni aggiornamento riuscito viene scritto un piccolo rapporto (`logs/urtc_update_report_*.json`: versione dello strumento, operatore (vuoto se non imposti `report_operator`), nome, dimensione e SHA-256 dell'immagine, versioni prima e dopo); porta il proprio SHA-256 così una modifica si nota, ma non è una firma.

**Intestazione nell'immagine**: un'immagine firmware costruita con l'intestazione sigillata (`stamp_image.py seal` di URTC-COMMON) indica nel file stesso l'hardware a cui è destinata, la sua versione, la sua lunghezza e il suo CRC-32. Prima del primo frame il flasher la legge e rifiuta un'immagine per un'altra scheda, una versione diversa dal nome del file, una lunghezza o un CRC-32 che non corrispondono, un'intestazione che nessuno ha sigillato e un file `.urimg` (l'intestazione davanti al binario, che non viene mai programmato). Un'immagine precedente senza intestazione viene programmata con un avviso; `image_header_policy` in `urtc_config.json` lo cambia: `accept` (senza avviso), `warn` (il valore predefinito) o `require` (rifiutarla).

**Installare deliberatamente una versione precedente**: il bootloader
normalmente rifiuta un'immagine validamente firmata se dichiara una
versione precedente a quella già installata (motivo di fallimento
verifica "rollback rifiutato") - questo impedisce che una versione con
una vulnerabilità già scoperta venga reinstallata. Se hai davvero bisogno
di tornare a una versione precedente di cui ti fidi, seleziona **«Consenti
il downgrade (bypassa l'anti-rollback) per questo aggiornamento»** (solo
scheda principale) prima di flashare - appare una seconda finestra di
conferma, poiché questo bypassa deliberatamente un controllo di
sicurezza. Questo carica comunque l'immagine precedente completa
attraverso il normale trasferimento, solleva solo il controllo
dell'ordine delle versioni per quel tentativo (`0x7FD` - vedi
`docs/CANBUS.TXT`); il numero di versione comunicato alla scheda proviene
dal `.manifest.json` del file quando ne esiste uno accanto ad esso (vedi
sezione 3 sopra), ricadendo sulla versione attualmente configurata di
questo strumento altrimenti, registrato chiaramente in ogni caso in modo
che non sia mai una supposizione silenziosa.

Una scheda con un bootloader attuale consente il downgrade solo con un ordine firmato (provato solo con un simulatore): il file `<immagine>.downgrade` accanto all'immagine, creato con `tools/sign_downgrade_order.py` del repository del firmware (serve la chiave di firma delle immagini). Senza, il flasher si ferma prima di inviare dati. Una scheda con un bootloader precedente non ha bisogno di alcun file.

### Programmare il chip completo via SWD/JTAG (avanzato)

Il pannello «Programma il chip completo via SWD/JTAG (avanzato)» della
scheda di programmazione SWD/JTAG fa un flash completo di avvio - cancella l'intero chip in massa, poi scrive
da zero sia l'immagine del bootloader che quella dell'applicazione,
agli indirizzi reali del chip che corrisponde alla selezione **Chip di
destinazione** (vedi sotto). Questo è un **tipo di operazione
diverso** dalle sezioni 1-5 sopra:

|  | Aggiornamento CAN OTA (sezioni 1-5) | SWD/JTAG chip completo (sezione 6) |
|---|---|---|
| Auto-riparante se interrotto | Sì - lo slot di backup a immagine dorata garantisce che il firmware in esecuzione sopravviva | No - non eseguirà nulla finché non viene riprogrammato |
| Recuperabile | Automaticamente, nessuna azione necessaria | Sì - basta ricollegare e flashare di nuovo via SWD; la porta di debug non dipende dal contenuto della flash. Solo un vero blocco permanente (option byte RDP2) impedirebbe questo, e niente in questo strumento imposta option byte |
| Tocca il bootloader | Mai | Sì, per design |
| Richiede | Un adattatore USB-CAN | Una sonda SWD/JTAG (ST-Link o simile) |
| Uso tipico | Aggiornamenti firmware di routine | Primo avvio su un chip vuoto, o recupero di una scheda inutilizzabile |

**Chip di destinazione:** "Questa scheda (principale)" o "Slave di
espansione" - stesse 2 opzioni del selettore proprio della scheda
CAN-OTA, ma una scelta davvero separata qui: SWD/JTAG richiede una
sonda fisicamente collegata al chip corrispondente a questa selezione,
poiché non esiste alcun bridge (a differenza di CAN-OTA) che permetta a
una singola connessione di raggiungere entrambi. Cambiare questo
modifica automaticamente gli indirizzi flash usati:

| | Scheda principale (STM32F303CC) | Slave di espansione (STM32F303CBT6) |
|---|---|---|
| Indirizzo bootloader | `0x08000000` (regione 32K) | `0x08000000` (regione 18K) |
| Indirizzo applicazione | `0x08008000` (regione 112K) | `0x08005000` (regione 54K) |
| Stringa target pyOCD | `stm32f303cc` | `stm32f303cb` |

Entrambe le stringhe target sopra sono la migliore ipotesi di questo
progetto sul nome reale del target pyOCD per ciascun chip, non
confermata contro un'installazione pyOCD dal vivo mentre questo veniva
scritto (la copertura STM32 in pyOCD arriva in gran parte tramite
CMSIS-Pack piuttosto che target integrati) - se il flashaggio fallisce
con un errore tipo «target not found», esegui tu stesso `pyocd list
--targets --name stm32f303` e `pyocd pack install <il nome reale>`
scarica il CMSIS-Pack corretto.

**Richiede uno tra** (lo strumento rileva automaticamente quale è
disponibile e abilita solo quelli che trova):
- **pyOCD** - `pip install pyocd`. Libero, open-source, nessuna
  installazione separata oltre al pacchetto pip.
- **STM32CubeProgrammer** - lo strumento ufficiale di ST, installato
  separatamente da [st.com](https://www.st.com). Se lo hai già per
  altri lavori STM32, non serve installare nient'altro qui.

Entrambi vengono eseguiti come sottoprocessi da riga di comando, non
importati come librerie Python - vedrai il comando esatto registrato
prima che venga eseguito.

**Formati file:** `.bin` (richiede l'indirizzo fisso che questo
strumento già conosce - non lo inserisci tu) o `.hex` (porta il proprio
indirizzo, usato così com'è). Mescolare va bene - bootloader come
`.hex` e applicazione come `.bin`, o viceversa, entrambi funzionano.
Entrambi i selettori file validano il file scelto (dimensione plausibile
per lo slot di destinazione, e - dove il formato permette di
controllarlo con sicurezza - un puntatore di stack iniziale plausibile)
prima di lasciarti procedere, allo stesso modo in cui già faceva il
selettore firmware del percorso CAN.

**La connessione viene controllata prima che venga eseguito nulla di
distruttivo**, richiedendo **evidenza positiva** di una sonda/target
reale invece della sola assenza di un errore - il codice di uscita
stesso di STM32CubeProgrammer non è un segnale affidabile di
successo/fallimento da solo, quindi un controllo di connessione dedicato
(`pyocd list --probes`, o un `-c port=SWD` solo-connessione per
STM32CubeProgrammer) viene eseguito prima che il passo di cancellazione
in massa lo faccia mai. L'output di ogni comando successivo viene anche
esaminato per testo di fallimento noto come seconda protezione, nel caso
il codice di uscita di uno strumento da solo non sia affidabile in
qualche altra situazione.

**La simulazione (dry run) è attiva di default.** La prima volta, lasciala spuntata e
premi «Programma chip completo» - stampa i comandi esatti nel registro senza
toccare la scheda. Leggili, conferma che percorsi e indirizzi sembrino
corretti, *poi* deseleziona la simulazione e fallo per davvero.

**«Back up entire flash before erasing»** legge prima l'intera regione
flash da 256KB in un file `.bin`, tramite il comando stesso di
lettura-memoria-su-file dello stesso strumento (`-r` per
STM32CubeProgrammer, `commander savemem` per pyOCD) - un'assicurazione
reale qui, poiché a differenza di un aggiornamento CAN OTA (che lo slot
di backup a immagine dorata già protegge), una cancellazione completa
del chip non ha altro annullamento. Disattivato di default poiché
aggiunge 10-30s e non serve su un chip nuovo/vuoto; vale la pena
spuntarlo prima di sovrascrivere una scheda che sta già eseguendo
qualcosa. Se la lettura non produce effettivamente un file, la
cancellazione viene rifiutata invece di procedere senza il backup che
hai richiesto.

**Stato dei test:** la logica di controllo connessione sopra è stata
verificata contro output reale di STM32CubeProgrammer (sia un vero
log di connessione riuscita sia un fallimento documentato «No target
connected», entrambi provenienti dal forum comunitario stesso di ST) e
contro lo scenario esatto di falso successo che ha colpito un utente
reale. La sequenza completa di cancellazione/programmazione/verifica
contro un vero ST-Link e un vero STM32F303CC non è ancora stata
esercitata end-to-end - l'ambiente che ha scritto questo non ha accesso
USB. Tratta un primo vero tentativo completo con la dovuta cautela -
prima una scheda di riserva/test se ne hai una, e tieni presente un
piano di riserva (lo strumento di flash stesso di STM32CubeIDE, o
`st-flash`) nel caso qualcosa della tua specifica versione di pyOCD o
sonda non corrisponda a ciò che si assume qui.

### Diagnostica — attività del bus, velocità del bus e pacchetti di debug

**Selettore della velocità del bus + auto-rilevamento** (solo Seriale/SLCAN): il bus di
URTC è fisso a 1 Mbit/s, che rimane il default - questo serve per un
adattatore mal configurato o per il debug di una scheda non standard.
**Auto-rilevamento** si limita ad *ascoltare*: apre l'adattatore in modalità
solo ascolto SLCAN (`L`) a ogni velocità standard a turno e si ferma al primo
in cui sente un frame CAN valido, quindi non trasmette mai e non può
disturbare un bus in funzione. Richiede perciò che altri nodi stiano
trasmettendo e che l'adattatore supporti la modalità solo ascolto; su un
bus silenzioso (o con un adattatore senza tale modalità) non trova nulla e
scegli la velocità a mano. Non ancora connesso quando ci clicchi. La velocità del bus
di SocketCAN è impostata a livello di sistema operativo (`ip link`), quindi
questo controllo è disabilitato per quel trasporto - non c'è nulla qui da
provare.

**Un bus che mescola le velocità**: una testa a una velocità diversa da quella del bus non si sente, quindi non può dichiarare la propria velocità. Il flasher non interroga il bus in modo continuo: ascolta i frame di salute (`0x1B8`) che passano mentre lavora (scrittura, rilettura) e, al termine dell'operazione, scrive un avviso nel registro se le teste ascoltate mostrano contatori di errore o un bus-off, o se sul bus c'è una testa nota per essere fatta per 500 kbit/s. `"bus_health"` in `urtc_config.json` imposta le soglie: `"tec_warn"`, `"rec_warn"` e `"bus_off_warn"` (interi da 1 a 255; 96, 96 e 1 per impostazione predefinita) e `"legacy_heads"` (nomi o numeri di serie delle teste fatte per 500 kbit/s). Un valore fuori dai limiti mantiene il valore predefinito. Provato con un trasporto simulato; nulla è stato eseguito su un bus reale.

**Attività bus** («Controlla (2s)», accanto a Interroga): conta frame di
protocollo reali effettivamente viste durante una finestra fissa di 2
secondi sul trasporto connesso. Questo deliberatamente **non** è la
stessa cosa di una vera percentuale di carico bus CAN - richiederebbe
un'interrogazione netlink (SocketCAN) o estensioni specifiche
dell'adattatore (SLCAN) che questo strumento non ha un modo standard e
senza dipendenze per ottenere per il controller del *proprio adattatore*.
Ciò che dà: un segnale autentico,
direttamente misurato, di «c'è qualcosa che parla su questo bus, e
approssimativamente con quale frequenza», su entrambi i trasporti. Per
SocketCAN nello specifico, mostra anche il delta di 2 secondi delle
statistiche di interfaccia stesse di Linux
(`/sys/class/net/<iface>/statistics/`) - contatori base rx/tx/error/drop
che ogni interfaccia espone, letti come file semplici, nessuna
dipendenza extra. Connettersi via SocketCAN legge anche
`/sys/class/net/<iface>/carrier` - un file semplice 0/1 che ogni
interfaccia Linux espone. Quando un controller CAN va in bus-off, il
driver del kernel chiama `netif_carrier_off()`, quindi «nessun carrier»
qui è evidenza reale di un bus-off o link similmente morto, registrato
come avviso con il comando esatto di ripristino (`sudo ip link set
<iface> down && sudo ip link set <iface> up type can bitrate 1000000
restart-ms 100`). Questo strumento non esegue quel comando da solo -
ripulire un vero bus-off richiede abbassare e rialzare l'interfaccia a
livello kernel, il che richiede root e conta come modifica alla
configurazione di rete di sistema, non qualcosa da fare silenziosamente
per tuo conto.

**Contatori di errore (TEC/REC)** (accanto ad Attività bus): a
differenza dei contatori dell'adattatore sopra, questo chiede alla
**scheda stessa** il proprio Transmit/Receive Error Counter del
controller CAN (`0x7FB`/`0x7FC` - vedi `docs/CANBUS.TXT`), risposto da
qualunque cosa sia in esecuzione in quel momento, applicazione o
bootloader. Verde significa che entrambi i contatori sono a 0
(error-active, sano); arancione significa che uno o entrambi sono
diversi da zero ma sotto 128 (ancora error-active, ma qualcosa sta
causando ritrasmissioni); rosso significa 128 o più (error-passive o
peggio) o nessuna risposta (firmware/bootloader datato che non
implementa ancora `0x7FB`, o scheda non connessa). Un TEC in costante
salita con un REC piatto in genere indica che le trasmissioni di questa
scheda non ricevono conferma - nessun altro nodo sul bus, o un problema
di cablaggio/terminazione/velocità del bus specifico della connessione di questa
scheda.

**Esporta Pacchetto Debug** (sopra il registro): salva uno `.zip` con il
registro attuale a schermo, diagnostica di base del sistema (SO,
versione Python, quali strumenti sono stati trovati, trasporto/porta/
velocità del bus attuale), e il file firmware CAN attualmente selezionato - utile
per consegnare un quadro completo a chi ha scritto il firmware se
qualcosa va storto sul campo, invece di copiare il registro
a mano.

### SWD/JTAG — formati file, verifica slot, e selezione sonda

**Formati file**: i selettori bootloader/applicazione della sezione SWD
accettano `.bin`, `.hex`, e `.elf`/`.axf`. ELF/AXF viene analizzato con
una piccola quantità di unpacking di struct scritto a mano (solo header
ELF + program header - niente simboli, niente section header),
deliberatamente senza usare `pyelftools`: questo progetto rimane a zero
dipendenze fuori dalla libreria standard, e il parsing ELF completo è
più di quanto serva a questo specifico controllo di plausibilità.
Verificato contro il `BOOTLOADER.elf`/`APP.elf` compilato reale di
questo progetto stesso - entrambi validano correttamente ai loro
indirizzi di caricamento reali (`0x08000000`/`0x08008000`), non solo
file di test sintetici. Solo ARM little-endian a 32 bit, che è tutto ciò
che un target Cortex-M è mai. La dimensione dichiarata di un file `.hex`
è il conteggio reale di byte occupati, non l'intervallo di indirizzi
dal suo record più basso al più alto - quindi un file sparso (un
piccolo blocco di firmware reale più un blocco distante e separato di
option byte o dati di calibrazione, che alcuni toolchain STM32
raggruppano in un'unica esportazione) valida sul suo contenuto reale
invece che sul divario tra loro. Un'immagine firmware grezza sotto
un'estensione diversa da `.bin` (`.img`, `.rom`, o nessuna estensione -
selezionabile tramite l'opzione «Tutti i file» del selettore file)
ottiene il suo indirizzo base da in quale slot lo stai caricando, allo
stesso modo di un `.bin`.

**Verifica slot bootloader/applicazione**: i selettori file verificano
che ogni immagine sia pensata per lo slot in cui viene messa, non solo
che sembri firmware valido di *qualche* tipo. Un'immagine bootloader e
una applicazione hanno un puntatore di stack ugualmente plausibile -
stesso chip, stessa RAM - quindi quel controllo da solo non può
distinguerle se una finisce nello slot dell'altra. Ciò che può: il
**gestore di reset** di un'immagine linkata è un indirizzo assoluto e
reale fissato al momento del linking, e punta solo dentro la regione
per cui è stata effettivamente linkata. Verificato contro il
`BOOTLOADER.bin`/`APP.bin` compilato reale di questo progetto stesso: i
loro gestori di reset sono `0x08000785` e `0x0800C0CD` rispettivamente,
ciascuno correttamente dentro l'intervallo di indirizzi del proprio slot
e fuori da quello dell'altro - quindi mettere uno dei due nello slot
sbagliato viene rilevato e bloccato, non accettato in silenzio. La
stessa logica si applica a `.hex`/`.elf`, controllati contro il proprio
indirizzo di caricamento incorporato.

**Controlla Option Bytes** (stessa scheda di programmazione SWD/JTAG, solo STM32CubeProgrammer - pyOCD
non espone questo allo stesso modo via CLI): un dump di sola lettura
`-ob displ`, senza cancellazione/scrittura. Segnala il livello RDP con
la stessa cura che tutto questo strumento prende riguardo al rischio
SWD:
- **RDP0** - nessuna protezione, normale per una scheda di sviluppo.
- **RDP1** - reversibile tramite il Read Unprotect di CubeProgrammer, ma
  quello cancella il chip in massa come parte della rimozione - non
  qualcosa che questo strumento fa per te automaticamente.
- **RDP2** - l'unico blocco davvero **permanente** di tutto questo
  progetto. A differenza di ogni altro rischio documentato sopra (tutti
  recuperabili via SWD), RDP2 disabilita la porta di debug per sempre
  per design dello stesso ST. Questo controllo esiste per rilevarlo
  prima di un'operazione a chip completo, non dopo.

**Selezione sonda** (stessa scheda): se più di uno ST-Link/sonda è connesso
alla volta, ogni comando richiede di sceglierne uno esplicitamente dal
menu a tendina Sonda - niente «quello che il SO enumera per primo». Con
esattamente una sonda connessa, viene auto-selezionata; con zero o
diverse, premi Aggiorna e scegli. Questo si applica sia al flash a chip
completo che al controllo option byte, poiché entrambi sono
sufficientemente vicini al distruttivo perché indovinare la scheda
sbagliata sia un rischio reale su un banco con più dispositivi.

**Le scritture di pyOCD sono verificate con una rilettura esplicita**,
non solo fidandosi del codice di uscita. Il comando `flash` stesso di
pyOCD salta la riscrittura di pagine che già corrispondono
(un'ottimizzazione di velocità, non un rapporto di verifica), quindi
questo strumento aggiunge un passo `commander compare` contro entrambe
le immagini dopo la scrittura - un vero controllo byte per byte, come
già fa il flag `-v` di STM32CubeProgrammer. Solo per `.bin`: `compare`
controlla il contenuto della flash contro i byte grezzi del file, il
che non corrisponderebbe correttamente alla codifica propria di un file
`.hex`/`.elf` anche dopo un flash riuscito, quindi quei 2 formati
saltano questo specifico passo e si affidano invece alla verifica
interna in tempo di scrittura propria di pyOCD.

### Telemetria di trasferimento e dettaglio fallimento verifica

**Telemetria di trasferimento**: il registro mostra i KB/s effettivi e
il tempo trascorso per pagina durante un aggiornamento CAN, più una riga
di riepilogo alla fine (tempo totale, KB/s medio, quanti retry di ACK
pagina sono avvenuti). Puramente informativo - non cambia il
comportamento di flash, rende solo più facile distinguere a colpo
d'occhio «questo va solo lento» da «qualcosa non va davvero».

**Motivi specifici di fallimento verifica**: se la verifica fallisce
durante un aggiornamento CAN, `bootloader_protocol.c` invia un byte motivo
accanto allo stato `0x05` (verifica fallita) - trasferimento
incompleto, discrepanza CRC32, discrepanza di firma, o discrepanza
HardwareID, invece che ogni fallimento sembri identico. Vedi
`docs/CANBUS.TXT` per il formato esatto del frame (`0x7F5`, DLC 2 per
questo stato specifico). Questo strumento e il bootloader concordano su
questo formato di frame, quindi flasha entrambi insieme se stai
costruendo un bootloader personalizzato con una versione diversa del
protocollo.

**Lo stesso dettaglio per lo slave di espansione**: un aggiornamento
fallito dello slave (Destinazione: «Slave di espansione») interroga
`0x219` subito dopo che `0x215` segnala `STATUS_VERIFY_FAIL`,
inoltrando il proprio `REG_VERIFY_FAIL_REASON` del bootloader slave -
gli stessi 5 motivi di sopra, solo raggiunti tramite il bridge I2C
invece che letti direttamente da un frame CAN. Richiede un bootloader
slave che implementi `0x219` (aggiunto insieme al supporto di questo
strumento per esso); un bootloader slave più vecchio semplicemente non
risponde a quella richiesta, e questo strumento ricade sul messaggio
generico «verifica fallita».

### Cancellazione opzionale della F-RAM prima di flashare

La sezione 3 ha una casella di controllo, **«Cancella anche la F-RAM di
persistenza prima di flashare»** - disattivata di default. Se spuntata,
invia il comando di cancellazione a payload magico (`0x192` - vedi
`docs/CANBUS.TXT`) alla F-RAM di persistenza FM24CL64B della scheda
prima che inizi la sequenza di aggiornamento, cancellando qualsiasi
stato di parametri strumento avesse salvato.

**Non necessario per un aggiornamento normale.** Una discrepanza di
versione nel layout stesso del record salvato viene già rilevata e
ignorata in sicurezza al prossimo avvio (vedi la sezione persistenza
parametri di `src/F303-master/README.md`) - questa casella esiste
per una pulizia davvero completa, non perché saltarla lascerebbe
qualcosa di rotto.

**Funziona solo mentre l'applicazione è in esecuzione** - il bootloader
stesso non gestisce affatto `0x192`, lo fa solo `firmware_can_global_post.c`. Questa
casella viene saltata in silenzio (con una riga di registro che spiega
perché) se la casella «la scheda sta attualmente eseguendo
l'applicazione» sopra non è spuntata, poiché in quel caso si presume che
la scheda sia già nel bootloader.

**Una conferma mancante non ferma il flash.** Se il frame di conferma
del comando di cancellazione stesso non torna entro 2 secondi, questo
viene registrato come avviso e l'aggiornamento firmware reale procede
comunque - cancellare è un passo secondario e opzionale accanto allo
scopo reale di questo strumento, non qualcosa che dovrebbe interrompere
un aggiornamento altrimenti riuscito per l'assenza del proprio
frame di conferma. Controlla lo stato della F-RAM separatamente (il
pulsante Interroga Stato stesso di `URTC Tester`) se questo ti importa.

<!-- urtc-section:heads -->
### Più teste utensile su un bus

Il firmware può far condividere un bus CAN a più teste utensile (l'estensione multinodo). È **disattivata per impostazione predefinita**, e un bus con una sola testa funziona esattamente come prima. La finestra **Teste** trova le teste, elenca ciascuna con indirizzo, utensile e numero di serie, e mostra il suo stato: pronta, selezionata, conflitto di indirizzo, guasto memorizzato, nel suo bootloader o persa. Ne selezioni una, il programma chiede conferma e solo dopo le invia qualcosa; finché sul bus ci sono più teste, un comando viene rifiutato finché una non è selezionata e l'ha confermato. Se la testa selezionata si perde, tutte le teste passano allo stato sicuro (una casella della finestra lo disattiva). Provata solo contro un modello del bus, non con schede. Vedi `docs/MULTINODE.md` in URTC-COMMON.
<!-- /urtc-section:heads -->

<!-- urtc-section:bus_scenarios -->
### Guasti del bus simulato

Un piano o un aggiornamento può essere eseguito contro un bus simulato che si comporta male come uno reale, senza hardware. Uno scenario è un file JSON (`urtc-scenario/1`) che elenca i guasti: frame persi, ripetuti, riordinati, ritardati, persi a raffiche o accorciati, un nodo che resta in silenzio o rifiuta un comando dicendo perché, e una testa in configurazione libera (`0x1F`) che risponde a `0x1A3` e `0x1A2` in modi diversi. Nulla cambia se non lo chiedi: l'opzione è `--scenario FILE` (con la testa simulata del tester o il trasporto mock del flasher), il file viene controllato con rigore e rifiutato se qualcosa non si capisce, e un adattatore reale non ne accetta mai. Lo stesso scenario con lo stesso seed dà gli stessi frame nello stesso ordine, e `bus_scenario.py generate --seed N` scrive scenari di prova che combinano i guasti. L'esecuzione lascia il consueto record di evidenza (`urtc-evidence/1`), che dice che il bus era una simulazione e con quale scenario e seed. Uno scenario può togliere frame, ripeterli o spostarli, ma non può far dire a un nodo che qualcosa ha funzionato. Formato e regole: [Scenari del bus](https://github.com/JuanenRac/URTC-COMMON/blob/main/docs/BUS_SCENARIOS.md).
<!-- /urtc-section:bus_scenarios -->

## 🔒 Sicurezza e protezione

| Rischio | Difesa |
|---|---|
| Flashare un'immagine sulla scheda sbagliata | Il controllo dell'HardwareID del protocollo del bootloader, fatto prima di scrivere qualsiasi cosa |
| Un'immagine corrotta, non firmata o manomessa | I controlli di integrità dell'immagine; un manifesto il cui `sha256` non coincide con il file viene rifiutato prima di qualsiasi traffico sul bus, un'immagine non firmata viene rifiutata e la firma pubblicata viene inviata senza alcuna chiave; la firma di release (Ed25519) viene verificata prima di usare l'immagine di una release |
| Installare per errore un'immagine più vecchia | Il controllo anti-rollback del bootloader; un ritorno voluto richiede l'autorizzazione di downgrade |
| Un aggiornamento fallito che lascia la scheda inutilizzabile | Il modello golden-image: lo slot di backup conserva il firmware precedente, un frame di conferma perso si recupera chiedendo di nuovo la versione invece di segnalare un falso errore, e lo slot principale può essere riletto prima |
| Un aggiornamento manomesso di questo programma | «Cerca aggiornamenti» accetta solo un pacchetto con SHA-256 e firma Ed25519 validi (la chiave delle release, fissata nel programma), installa solo dopo una conferma e mai durante un trasferimento, e conserva la versione precedente |

Il bootloader della scheda principale verifica un record Ed25519 dell'immagine rispetto a una tabella di chiavi pubbliche e non custodisce alcun segreto; la tabella della build ufficiale contiene le chiavi pubbliche di firma delle immagini delle release, e una build di banco si fida di una chiave pubblica di sviluppo, quindi chiunque può fare un'immagine che un bootloader del genere accetta. Niente di tutto questo è girato su una scheda reale.

### Affidabilità durante un aggiornamento CAN, e log di sessione

Se l'ACK di una pagina non arriva entro la normale finestra di 3s
durante un aggiornamento CAN, lo strumento attende di nuovo (non reinvia i
dati della pagina) fino a due volte in più con un breve backoff prima di
arrendersi. Questo aiuta solo con un ACK semplicemente in ritardo: il
bootloader invia ogni ACK di pagina una sola volta e non lo ripete mai,
quindi un ACK realmente perso non si può recuperare e l'aggiornamento
viene interrotto con un errore (la scheda resta nel suo bootloader e
l'aggiornamento si può semplicemente rilanciare). Lo strumento non reinvia
deliberatamente i dati della pagina a un timeout - se i dati fossero
arrivati bene, reinviare farebbe leggere al bootloader quei byte come
l'inizio della *prossima* pagina, desincronizzando il trasferimento.
Durante l'attesa, l'heartbeat stesso del bootloader (inviato
approssimativamente una volta al secondo) viene confrontato con il
progresso che la pagina implicherebbe e il registro segnala quando
coincidono; l'heartbeat è una percentuale intera, quindi è solo un
indizio, non la prova che la pagina sia arrivata, e non cambia mai
l'esito.

Ogni sessione scrive anche un file di log con marca temporale in
`logs/` (`urtc_flasher_YYYYMMDD_HHMMSS.log`),
indipendente dal registro a schermo - utile per consegnare una traccia
completa a chi ha scritto il firmware se qualcosa va storto sul campo.
Questa cartella viene creata automaticamente ed è sicura da eliminare;
nulla rilegge vecchi log. Vengono conservati solo i 30 log di sessione più recenti; se la cartella accanto al programma non è scrivibile (installazione in sola lettura), si usa una cartella per utente (`%LOCALAPPDATA%\URTC-Flasher\logs` su Windows, `~/.local/state/urtc-flasher/logs` altrove).

## 🔌 Interfacce

Per pipeline CI, banchi di prova, o scripting da linea di produzione
dove non c'è display:

```
python3 urtc_flasher.py --cli --port /dev/ttyACM0 --file firmware.bin
```

```
usage: urtc_flasher.py --cli [-h] [--transport {serial,socketcan,python-can,mock}] --port PORT
                             --file FILE [--no-trigger] [--force]
```

Codici di uscita: `0` successo, `1` errore protocollo/connessione, `2`
argomenti errati o un file firmware che fallisce la validazione (passa
`--force` per flasharlo comunque), `130` annullato con Ctrl+C. Copre
solo il percorso di aggiornamento CAN OTA (sezioni 1-3) - il percorso
completo SWD/JTAG del chip è deliberatamente solo-GUI per ora, data
quanto più è in gioco se un'esecuzione scriptata ottiene una
combinazione file/target sbagliata senza che nessuno stia osservando.

**`--transport python-can`** usa il pacchetto opzionale `python-can` (`pip install python-can`) per PCAN, Kvaser, gs_usb/candleLight e le altre interfacce supportate, così l'adattatore non va riscritto con SLCAN: `--port` è allora `<interfaccia>:<canale>` (ad esempio `pcan:PCAN_USBBUS1`) e il bus si apre a 1 Mbit/s. La finestra offre gli stessi adattatori quando `python-can` è installato: quelli che trova per PCAN, Kvaser e gs_usb e quelli indicati nella variabile d'ambiente `URTC_PYTHON_CAN` (`<interfaccia>:<canale>` separati da virgole), elencati come `python-can:<interfaccia>:<canale>`; la velocità del bus di quella connessione è fissa a 1 Mbit/s. La finestra può anche essere avviata con `--firmware PERCORSO` per avere già selezionata un'immagine (non si scrive nulla su una scheda finché non ci si connette e non si conferma l'aggiornamento).

**`--transport mock`** esegue l'intera sequenza di aggiornamento contro
un bootloader simulato, in memoria, invece di una scheda reale - nessun
adattatore, nessuna porta, niente di fisico coinvolto:

```
python3 urtc_flasher.py --cli --transport mock --file firmware.bin --no-trigger
```

Utile per testare la logica propria di questo strumento (comportamento
di retry, gestione timeout, codici di uscita) in una pipeline CI o prima
di toccare hardware reale - non qualcosa che parla con una scheda reale.
`--mock-fail 0x03` (o qualsiasi altro valore `VERIFY_FAIL_REASON_*` da
`docs/CANBUS.TXT`) fa fallire la verifica dell'aggiornamento simulato
invece di avere successo, per testare il percorso di fallimento allo
stesso modo.

- **Storico delle operazioni.** Il pulsante **Storico**, accanto a Guida, apre i record di evidenza (`urtc-evidence/1`) che URTC-FLASHER ha scritto nella sua cartella dei log. Ogni riga mostra il tipo, il risultato, lo strumento, la scheda e le versioni, dal più recente; un record modificato dopo la scrittura, un file che non è JSON o un record di un altro formato viene mostrato come non valido, con ciò che non va. L'elenco si può filtrare per risultato e per testo o ridurre ai record che falliscono; rilegge la cartella a ogni apertura, mostra al massimo 500 righe (e indica quante sono) e non modifica nulla sul disco. È la stessa finestra in URTC-FLASHER, URTC-TESTER e URTC-UPDATER, condivisa da URTC-COMMON, nelle otto lingue. Da riga di comando, `python urtc_flasher.py --history FOLDER [--json]` elenca i record di una cartella, controlla ciascuno e termina con stato 1 se uno non è valido; non apre alcun bus.

## ⚙️ Configurazione

Questo strumento **non contiene alcuna chiave di firma**. La build URTC
firma ogni immagine applicativa e pubblica la firma accanto, in
`<immagine>.imgsig` (più `<immagine>.manifest.json` e `<immagine>.sha256`); il
flasher invia quella firma pubblicata e rifiuta un'immagine il cui sha256
non corrisponde al suo manifest. Scaricando un'immagine da GitHub vengono
scaricati anche entrambi i file, e `python tools/sync_firmware.py` aggiorna
la cartella `firmware/` inclusa dalla build URTC (`--check` la verifica). Per impostazione predefinita prende l'insieme dagli asset dell'ultima release di URTC (`--release TAG` ne sceglie un'altra); in alternativa si può passare come argomento una cartella locale, ad esempio una build URTC locale.
Un'immagine compilata in proprio ha
bisogno del suo record `<immagine>.imgsig` (un bootloader da banco si fida della
chiave pubblica di sviluppo): i bootloader attuali non installano nulla senza.
Una chiave (`hmac_key_hex` in `urtc_config.json`, sotto) serve solo a una scheda
da banco con un bootloader della generazione precedente, quando non c'è né un
record né una firma pubblicata; senza, tale immagine viene rifiutata invece di
essere firmata con una chiave inventata. Vedi
`docs/FIRMWARE_SIGNING.TXT` in URTC. Il record Ed25519 di ogni immagine applicativa è il file `<immagine>.imgsig` pubblicato accanto ad essa; il flasher si limita a portarlo al bootloader, che lo verifica rispetto alla propria tabella di chiavi pubbliche (il flasher non custodisce alcuna chiave e non decide nulla). Le immagini di una build di banco sono firmate con la chiave pubblica di sviluppo (`signing_key_kind: dev`): chiunque può produrre un'immagine così.

**Oppure sostituisci qualsiasi cosa di questo senza toccare lo script:**
un `urtc_config.json` opzionale accanto a `firmware/` può impostare la
chiave di firma, l'HardwareID, e i valori della mappa di memoria - utile
per una revisione scheda diversa, una chiave ruotata, o (per i campi
della mappa di memoria) adattare questo strumento a una variante di chip
o schema di partizioni diverso, senza bisogno di una versione di script
nuova per ogni distribuzione:
```json
{
  "hardware_id": "0x0303CC01",
  "hmac_key_hex": "555254432D4859445241...",
  "app_max_size": 114688,
  "bootloader_max_size": 32768,
  "flash_page_size": 2048,
  "bootloader_flash_addr": "0x08000000",
  "app_flash_addr": "0x08008000",
  "frame_gap_ms": 1.0
}
```
`frame_gap_ms` è la pausa in millisecondi tra i frame di dati da 8 byte di un trasferimento (predefinito 1,0, da 0 a 50; 0 li invia uno dopo l'altro); un valore fuori da questi limiti torna al predefinito.
Un file di firmware senza la sua firma di release (`<immagine>.sig`) accanto viene rifiutato, e una firma errata viene sempre rifiutata. Per un'immagine compilata da te, imposta `require_release_signature` a `false` in `urtc_config.json` (solo `false` lo disattiva) oppure aggiungi `--allow-unsigned` sulla riga di comando per una singola esecuzione. `imgsig_precheck` controlla su questo computer il record `<immagine>.imgsig` prima del trasferimento, rispetto a una copia fissata della tabella di fiducia dei bootloader: `refuse` (predefinito) si ferma prima di inviare un solo frame se non si verifica, `warn` lo registra e prosegue, `off` salta il controllo; l'ultima parola spetta sempre al bootloader. Tutti i controlli dell'immagine avvengono prima di cancellare la F-RAM e prima di chiedere alla scheda di riavviarsi nel bootloader. Una chiave di firma si può indicare con un file (`hmac_key_file`, `slave_hmac_key_file`) perché non resti scritta in `urtc_config.json`.
Ogni campo è opzionale - sostituisci solo ciò che effettivamente sta
cambiando. Un file mancante ricade in silenzio sui default compilati; un
file presente ma rotto registra un avviso e ricade anch'esso su quei
valori, invece di far crashare lo strumento per un errore di battitura.
**Le sostituzioni della mappa di memoria e dell'HardwareID si applicano solo alle costanti proprie della scheda principale** (l'unica eccezione è `slave_hmac_key_hex`, la chiave di firma di uno slave di espansione della generazione precedente, che si può impostare anche qui sebbene non venga firmato nulla con essa, perché il bootloader attuale dello slave non custodisce alcuna chiave) - gli equivalenti propri del chip
slave di espansione (`SLAVE_BOOTLOADER_FLASH_ADDR`,
`SLAVE_APP_FLASH_ADDR`, `SLAVE_HARDWARE_ID`, ecc.) sono fissi nel
proprio `flasher_config.py`, poiché i valori reali di quell'hardware
sono già confermati contro i propri script di linking reali invece di
richiedere una sostituzione a tempo di deployment come richiedono
invece i default propri della scheda principale. Quale fonte è attiva
viene registrato all'avvio, quindi è sempre visibile quali valori una
data sessione ha effettivamente usato. `hardware_id`
accetta sia una stringa JSON (`"0x0303CC01"`) che un numero JSON semplice
(`50580689`) - quale sia più naturale a seconda di come viene generato
il file. `app_max_size`, `bootloader_max_size`, `flash_page_size`,
`bootloader_flash_addr`, e `app_flash_addr` sono anch'essi sostituibili
qui, accanto alla chiave di firma e all'HardwareID sopra - utile se
questo strumento viene mai adattato a una variante di chip o schema di
partizioni diverso.

- **Un `hardware_id` fuori intervallo.** Un `hardware_id` oltre i 32 bit viene segnalato come saltato e resta in vigore l'HardwareID integrato, come per qualsiasi altro valore non valido.

**I suoi dati tra un aggiornamento e l'altro:** una copia installata dall'aggiornamento del programma tiene le impostazioni, il firmware scaricato e i log in una cartella `data` accanto alle sue versioni, quindi un aggiornamento non li lascia indietro. Una copia eseguita da una cartella estratta li tiene accanto al programma.

## 🚀 Avvio rapido

### Fai parlare CAN al tuo adattatore

Quale di questi ti serve dipende dalla tua piattaforma e da quale
trasporto userai:

**Linux, percorso SocketCAN (consigliato se il tuo adattatore lo
supporta):**
Niente da flashare sull'adattatore stesso. Attiva l'interfaccia una
volta per avvio (o aggiungila alla configurazione di rete per farla
persistere):
```
sudo modprobe can vcan gs_usb   # gs_usb copre la maggior parte delle schede della famiglia CANable
sudo ip link set can0 type can bitrate 1000000
sudo ip link set can0 up
```
Se il tuo adattatore si enumera con un nome diverso da `can0`, controlla
`ip link show` (o `dmesg` subito dopo averlo collegato) per il nome
reale. Alcuni adattatori richiedono `slcand` invece di un driver nativo
- se `ip link show` non mostra alcuna interfaccia CAN dopo averlo
collegato, questo è probabilmente il tuo caso; consulta la
documentazione del tuo adattatore per l'invocazione di `slcand`, che
crea un'interfaccia `slcan0` che poi attivi allo stesso modo di sopra.

**Windows, o Linux tramite il percorso Seriale/SLCAN:**
Una CANable Pro v2 viene spedita di default con firmware
**candleLight**, che parla con l'host usando il protocollo `gs_usb` -
lo stesso che il driver `gs_usb` di SocketCAN su Linux si aspetta
nativamente (vedi sopra). Quel protocollo **non** si presenta come
porta seriale, che è ciò di cui ha bisogno questo percorso. Per usare
Seriale/SLCAN invece (obbligatorio su Windows; opzionale su Linux):

1. Scarica firmware compatibile con SLCAN per il tuo adattatore (cerca
   «canable slcan firmware» — ci sono alcuni fork mantenuti; usa quello
   indicato dalla documentazione del tuo adattatore).
2. Metti l'adattatore in modalità DFU/bootloader (di solito un pulsante
   BOOT tenuto premuto durante l'accensione, o un jumper - controlla la
   documentazione del tuo adattatore).
3. Flasha il firmware SLCAN usando lo strumento di flash del produttore
   del tuo adattatore o `dfu-util`.
4. Ricollega - ora dovrebbe enumerarsi come porta seriale: una porta COM
   su Windows, o in stile `/dev/ttyACM0`/`/dev/ttyUSB0` su Linux.

Se il tuo adattatore esegue già firmware SLCAN, salta direttamente al
passo 2 qui sotto.

Una riga SLCAN ricevuta la cui lunghezza reale non corrisponde a ciò che
implica il suo stesso DLC dichiarato viene trattata come malformata e
saltata, invece che analizzata dai suoi primi N caratteri esadecimali
indipendentemente da ciò che segue - utile da sapere se stai facendo
debug contro un adattatore rumoroso o non standard.

### Installazione ed esecuzione

**Windows:**
```
python -m pip install -r requirements.txt
python urtc_flasher.py
```
Oppure compila un `.exe` standalone con `build_exe.bat` (vedi quel
file).

**Linux:**
```
python3 -m pip install -r requirements.txt
python3 urtc_flasher.py
```
Oppure compila un binario standalone con `./build_exe.sh` (prima
`chmod +x`).

Entrambi gli script passano `--noconfirm` a PyInstaller, quindi
ricompilare sopra un `dist/URTC_Flasher` già esistente lo sostituisce
direttamente invece di aspettare un prompt «Sostituire?» facile da
perdere nell'output di uno script.

#### Console visiva di controllo

La console **Qt Quick** è l'unica finestra del programma (provata solo contro il simulatore; i controlli dell'immagine usano SHA-256 e il record Ed25519). Si avvia con:
~~~
python urtc_flasher.py
~~~
Ha una superficie scura blu marino/ciano con una scheda di connessione, tabelle di firmware leggibili, un log di verifica scuro e un canale di avanzamento visibile, e copre tutto il flusso: l'aggiornamento CAN-OTA della scheda principale o dello slave di espansione (la scelta della destinazione; l'opzione «la scheda sta eseguendo l'applicazione», la cancellazione della F-RAM e l'autorizzazione al downgrade valgono solo per la scheda principale), una copia di sicurezza via CAN del firmware installato, il selettore della velocità del bus con la ricerca in solo ascolto, il download di una release GitHub, un selettore di file per qualsiasi `.bin`, il controllo dell'attività del bus, lo STATO SCHEDA, le 4 scritture di configurazione del dispositivo, la scoperta SWD/JTAG in sola lettura e la programmazione dell'intero chip via SWD/JTAG (cancellazione/scrittura, prova a vuoto, copia di sicurezza prima di cancellare, controllo RDP). Ogni azione che scrive sulla scheda chiede prima una conferma, l'autorizzazione al downgrade ne chiede una seconda, e chiudere la finestra durante un trasferimento chiede ancora. Nulla di tutto ciò è stato provato su una scheda reale. `python urtc_flasher.py --cli` è la modalità senza interfaccia (sezione 7).

#### Intestazione e strumenti

- **Intestazione** - lo stato della connessione, il selettore della lingua (la scelta viene salvata e si applica al prossimo avvio) e la versione.
- **Salva registri...** e **Salva il pacchetto di debug** - il log a schermo come testo semplice, oppure uno zip più completo con la diagnostica di sistema e il file di firmware selezionato (vedi «Diagnostica» più sotto). Ogni sessione viene scritta anche in `logs/` e le più recenti vengono conservate.
- **Informazioni su URTC Flasher** - versione e autore, con i pulsanti per **Readme** (nella lingua dell'interfaccia se esiste una traduzione), **Licenza** e la pagina **GitHub di URTC** del progetto.

**Lingua**: inglese di default.
Si cambia con il selettore della lingua nell'intestazione della finestra - salva immediatamente in `urtc_config.json` (lo stesso file usato per gli
override tecnici dell'hardware — la preferenza della lingua vive
semplicemente accanto a quelli), applicato al prossimo avvio. Le
traduzioni vivono in file di testo semplice sotto `language/`
(`english.lng`, `spanish.lng`, `italian.lng`, `french.lng`,
`german.lng`, `japanese.lng`, `chinese.lng`, `portuguese.lng`) come semplici coppie `CHIAVE=Valore`, una per riga - le
righe che iniziano con `#` e le righe vuote vengono ignorate, e un `\n`
letterale dentro un valore diventa un vero a capo (usato dalla manciata
di messaggi di dialogo multi-riga). Generati dal catalogo di URTC-COMMON (una traduzione si corregge lì e i file vengono riscritti, mai modificati a mano), o come punto di partenza per un'altra lingua (aggiungi `language/<nome>.lng`, aggiungi `("<nome>", "Nome
Nativo")` a `AVAILABLE_LANGUAGES` vicino all'inizio di
`flasher_config.py`, e imposta `"language": "<nome>"` in
`urtc_config.json`). Una chiave mancante da un file di lingua ricade nel
mostrare il nome della chiave stessa invece di andare in crash, e un
file di lingua mancante o illeggibile (modifica errata, nome file
sbagliato) ricade sull'inglese per l'intera interfaccia - in entrambi i
casi lo strumento resta usabile mentre si risolve il disallineamento.

**Permessi seriali su Linux:** se stai usando il percorso Seriale/SLCAN
e la connessione fallisce con «Permission denied», il tuo utente deve
essere nel gruppo proprietario dei dispositivi seriali (`dialout` su
Debian/Ubuntu; varia su altre distro):
```
sudo usermod -a -G dialout $USER
```
Esci e rientra (l'appartenenza al gruppo viene letta al login), poi
riprova. Lo strumento rileva questo errore specifico e mostra questa
stessa soluzione in un dialogo, ma vale la pena saperlo in anticipo.
SocketCAN non ha questo problema particolare — l'accesso a
un'interfaccia tipo `can0` non è controllato dal gruppo `dialout` — ma
attivare l'interfaccia in primo luogo (passo 1 sopra) richiede comunque
`sudo`, poiché è una modifica alla configurazione del dispositivo di
rete.

Usare `python -m pip`/`python3 -m pip` invece di un `pip` semplice evita
un problema comune su entrambe le piattaforme: lo script wrapper di
`pip` stesso non è sempre nel PATH anche subito dopo un'installazione
riuscita, mentre `-m pip` trova il modulo installato direttamente.

### Dove vanno i file di firmware

**La cartella parte vuota.** Le immagini firmware non sono conservate in questo repository: sono i file delle release di [URTC](https://github.com/JuanenRac/URTC). La finestra le scarica dalla release scelta, e `python tools/sync_firmware.py` riempie la cartella dall'ultima release ufficiale (o `--release TAG`). Ogni file è verificato con la firma della release (`.sig`, Ed25519) e i suoi digest prima dell'uso.
Questo strumento si aspetta una cartella `firmware/` proprio accanto a
`urtc_flasher.py`, nella radice di questo stesso repository:

```
├── assets/
│   └── URTC_LOGO_FLASHER.svg      <- sorgente del banner (vettoriale)
├── firmware/
│   ├── URTC_MAIN_FIRMWARE_v<version>.bin  <- metti qui i nuovi file .bin
│   └── URTC_*  <- tools/sync_firmware.py sostituisce i file URTC_* di questa cartella con quelli di una release; gli altri file restano
├── logs/                          <- creato automaticamente, un file per sessione
├── urtc_config.json               <- opzionale, non incluso di default (vedi «Configurazione» sopra)
├── urtc_flasher.py                <- punto di ingresso: argomenti CLI e avvio della finestra Qt Quick
├── flasher_config.py              <- I/O file di configurazione, caricamento lingua, costanti del protocollo
├── flasher_transports.py          <- SLCAN, SocketCAN, MockCAN
├── flasher_swd_tools.py           <- wrapper STM32CubeProgrammer / pyOCD
├── flasher_validation.py          <- validazione file firmware (.bin/.hex/.elf)
├── flasher_protocol.py            <- la macchina a stati CAN OTA stessa
├── flasher_github.py               <- elenca e scarica gli asset di una release GitHub di URTC
├── flasher_records.py             <- log di sessione (posizione, conservazione) e rapporti di aggiornamento
├── flasher_scenario.py            <- un aggiornamento dietro uno scenario di bus simulato, con orologio virtuale e il suo record di evidenza
├── pytest.ini / ruff.toml          <- impostazioni di pytest e ruff (controlli statici)
├── requirements.txt
├── build_exe.bat                  <- build standalone per Windows
├── build_exe.sh                   <- build standalone per Linux
└── README.md
```

Questo strumento è organizzato nei moduli sopra per responsabilità,
puramente per leggibilità - non c'è alcuna differenza funzionale tra
averli come file separati o come uno grande.

Questo è deliberato: l'intero repository è autonomo. Se vuoi solo
flashare una scheda - su un PC di officina, da una chiavetta USB,
ovunque - puoi copiare questo repository da solo, e funziona comunque.

**Puoi tenere lì più di un file `.bin`.** Ogni file firmware applicativo
viene controllato ed elencato - lo strumento non prende semplicemente
il primo che trova, e i binari bootloader (qualsiasi cosa con
«BOOTLOADER» nel nome - `URTC_BOOTLOADER.bin`,
`URTC_SLAVE_BOOTLOADER.bin`) vengono filtrati completamente da questa
lista, poiché CAN-OTA flasha solo firmware applicativo; un
aggiornamento del bootloader richiede invece SWD/JTAG (sezione 6
sotto). All'avvio (e ogni volta che clicchi **Aggiorna**), ogni `.bin`
rimanente in `firmware/` viene controllato contro lo stesso test di
plausibilità che il bootloader stesso applica a un'immagine nuova (i
suoi primi 4 byte devono sembrare un puntatore di stack iniziale reale
per la RAM di questo chip, e la sua dimensione deve entrare nello slot
principale). Ogni file appare nella lista con un ✓ o ✗ chiaro e il
motivo:

| File | Dimensione | Stato |
|---|---|---|
| URTC_MAIN_FIRMWARE_v<version>.bin | 71.8 KB | ✓ sembra valido |
| URTC_SLAVE_FIRMWARE_v<version>.bin | 33.9 KB | ✓ sembra valido |
| notes.txt.bin | 0.1 KB | ✗ la prima parola non sembra un puntatore di stack valido |

- **Esattamente un file passa il controllo** → viene selezionato per te
  nel momento in cui lo strumento si avvia. Un file non valido da solo
  nella cartella *non* viene auto-selezionato solo perché niente altro
  compete con esso.
- **Più di un file valido** → nulla viene auto-selezionato; scegli
  quello che vuoi dalla lista.
- **Selezioni comunque un file che sembra non valido** → lo strumento ti
  chiede prima di confermare. Questo controllo esiste per rilevare
  errori ovvi (file sbagliato, download troncato, un segnaposto vuoto) -
  non può rilevare tutto (un file corrotto ma plausibile, o uno firmato
  con la chiave sbagliata), a cui serve il controllo CRC32/firma del
  bootloader stesso durante il trasferimento reale.
- **Niente trovato, o vuoi un file da tutt'altra parte** → usa il
  pulsante **Sfoglia .bin...**, che funziona indipendentemente da dove
  vive realmente il file (ed esegue lo stesso controllo di validazione
  in entrambi i casi).
- **Vuoi l'ultima build senza doverla cercare tu stesso** → **Scarica da
  GitHub...** elenca i file allegati all'ultima release GitHub del
  repository URTC (`github.com/JuanenRac/URTC/releases`; i binari del
  firmware sono pubblicati come asset della release, non sono conservati
  in git) e ti permette di sceglierne uno da scaricare direttamente nella
  tua cartella `firmware/` locale - poi appare nell'elenco sopra come
  qualsiasi altro file, senza bisogno di riavviare. Scrivi un tag di
  release (per esempio `v0.3.5`) nella casella in alto nella finestra e
  premi **Carica** per elencare un'altra release invece dell'ultima. Il
  `.sha256` e il `.manifest.json` dell'immagine vengono scaricati insieme
  a essa. Vengono spostati in `firmware/` solo quando sono arrivati tutti: se uno fallisce, non resta alcuna immagine e una copia precedente viene conservata. Sono accettati solo file dagli host propri di GitHub
  (`github.com` e gli host di archiviazione degli asset a cui reindirizza)
  e un file la cui dimensione differisce da quella annunciata dalla
  release viene scartato. Usa l'API pubblica propria di GitHub (non
  autenticata, quindi soggetta al limite di 60 richieste/ora di GitHub se
  la usi molto in poco tempo; una variabile d'ambiente `GITHUB_TOKEN` lo
  alza) - niente qui richiede un account GitHub.

Ogni file di una release ufficiale ha una firma di release (`<file>.sig`, Ed25519): il flasher la verifica quando è presente e rifiuta una firma errata. Un insieme senza firme, come una pre-release da banco, è accettato da `tools/sync_firmware.py` solo con `--allow-unsigned`.

**`<nomefile>.manifest.json` e `<nomefile>.sha256`, accanto a ogni file
firmware** - pubblicati dalla build URTC per ogni immagine (e scaricati
insieme a essa da GitHub). Il manifest contiene la versione, lo `sha256` e,
solo per un'immagine applicativa compilata con una chiave per i bootloader precedenti, il valore `hmac_sha256` atteso dal bootloader (un HMAC-SHA256 a chiave condivisa che controllano solo i bootloader della generazione precedente; il record Ed25519 che verificano quelli attuali è il file `<immagine>.imgsig` accanto all'immagine; `signing_key_kind: dev` indica la chiave pubblica di sviluppo):

```json
{"component": "main_application", "version": "<version>", "sha256": "b48d4cd5...", "hmac_sha256": "b63a701e...", "signing_key_kind": "dev"}
```

Entrambe le impronte vengono verificate subito prima del flash e una
differenza **rifiuta il flash** prima di inviare qualsiasi cosa sul bus
(file sbagliato, download corrotto o manifest non aggiornato). Al
bootloader viene inviata la firma pubblicata e comunicata la versione del
manifest. Un file senza manifest (una build propria)
viene flashato con il suo record `<immagine>.imgsig`; senza record, solo per un
bootloader della generazione precedente e con una chiave di firma impostata in
`urtc_config.json` - vedi «Configurazione»
sopra. Provato solo con un bootloader simulato.

Anche un `<image>.sha256` o un `<image>.manifest.json` presente ma illeggibile
(vuoto, binario, troncato o senza digest dove ne è atteso uno) impedisce il
flash, e il messaggio indica il file. Gli stessi controlli vengono eseguiti
prima della programmazione via SWD/JTAG.

Aggiungere una build nuova più tardi: basta metterla in `firmware/` e
cliccare **Aggiorna** - nessun riavvio necessario.

<!-- urtc-section:first_flash -->
### Primo avvio senza hardware

1. Avvia la scheda virtuale: `python -m urtc_can.virtual_board`.
2. In un altro terminale imposta `URTC_VIRTUAL_PORT=socket://127.0.0.1:7777` e avvia il flasher: la scheda virtuale è nell'elenco delle porte.
3. Selezionala, premi Connetti, scegli un'immagine da `firmware/` (o cercala) e premi Avvia CAN-OTA.
4. La scheda virtuale predefinita accetta l'intero aggiornamento ma non controlla dimensione, firma né versione; per questi controlli avvia `python -m urtc_can.virtual_board --firmware-repo ../URTC --firmware-bootloader`, il bootloader del firmware compilato per il PC. Entrambe sono modelli: nulla di tutto ciò è girato su una scheda.
<!-- /urtc-section:first_flash -->

<!-- urtc-section:compatibility -->
### Requisiti e compatibilità

Quali versioni dei programmi URTC funzionano insieme, e quale versione del protocollo parla ciascuna, è elencato nella tabella di compatibilità generata da URTC-COMMON: [docs/COMPATIBILITY.md](https://github.com/JuanenRac/URTC/blob/main/docs/COMPATIBILITY.md). Le note di una versione dei repository che includono `tools/changelog_section.py` (il firmware, il flasher, il tester e l'updater) sono la sezione del CHANGELOG di quella versione seguita da questa tabella: `python tools/changelog_section.py VERSION --compat`.
<!-- /urtc-section:compatibility -->

## 🧪 Test

La suite ha 1387 test in 89 file (`python -m pytest tests -q`; con Qt su una macchina senza schermo, `QT_QPA_PLATFORM=offscreen`; i 110 che richiedono PySide6 vengono saltati senza): il protocollo CAN-OTA contro un vero trasporto `MockCAN` che riproduce un bootloader simulato completo (avvio, cancellazione, ricezione, dati di pagina e ACK, frame del record di firma, fine aggiornamento con un vero successo o uno specifico `VERIFY_FAIL_REASON`), le regole di firma, i controlli di integrità dell'immagine, il firmware incluso in `firmware/` rispetto ai suoi manifesti, i comandi SWD/JTAG costruiti con `dry_run`, i file di lingua e i pannelli Qt Quick. Tre script nella radice (`verify_qt_*.py`) pilotano i pannelli Qt end-to-end. La CI esegue anche `ruff check`, `python -m mypy` e `tools/ci_validate.py`. `MockCAN` è solo un modello scritto dal protocollo: è più indulgente del vero bootloader, quindi un'esecuzione verde non sostituisce una prova su una scheda reale.

### Operatività e strumenti

* **Primo avvio di un programma aggiornato:** Il launcher (`urtc_can/launcher.py`) esegue la versione a cui punta `current.txt` e torna da solo alla precedente se il primo avvio fallisce (termina con un errore prima che il programma segnali `mark_started`). Se `URTC_UPDATE_FIRST_START_MIN_S` è impostata a un numero di secondi maggiore di zero, è considerato fallito anche un primo avvio che termina con codice 0 prima di quel tempo; non definita, a 0 o negativa non cambia nulla, quindi un programma da riga di comando che termina presto di proposito non è toccato.

## 🏗️ Compilazione e rilascio

`build_exe.bat` / `build_exe.sh` costruiscono un programma autonomo con PyInstaller (entrambi passano `--noconfirm`, quindi ricostruire sopra un `dist/URTC_Flasher` esistente lo sostituisce direttamente); `build-test.sh` / `build-test.bat` controllano tutto senza costruire nulla né cambiare una versione. La versione del programma (`FLASHER_VERSION` in `flasher_config.py`, mostrata nel banner della finestra e nella barra del titolo) cambia solo con il passo esplicito `python bump.py`; eseguire dal sorgente e compilare non la toccano mai. Vedi `CHANGELOG.md` per la cronologia delle versioni.

## 📂 Struttura del repository

<p align="center">
  <img src="images/repository-structure.svg" alt="Struttura del repository URTC-FLASHER" width="100%">
</p>

<details>
<summary>Versione testuale dell'albero</summary>

```text
URTC-FLASHER/
├── urtc_flasher.py                                    punto di ingresso
├── qt_flasher.py                                      il pannello Qt Quick
├── flasher_*.py                                       protocollo, controlli, trasporti, SWD, registri
├── verify_qt_*.py                                     controlli end-to-end dei pannelli Qt
├── urtc_can/                                          protocollo, trasporti e aggiornamenti (copia)
├── urtc_ui/                                           aiuti per l'interfaccia (copia)
├── firmware/                                          dove vanno le immagini (all'inizio vuota)
├── tests/                                             89 file di test, uno per area
├── language/                                          gli otto file di lingua .lng
├── assets/                                            QML, banner e icona
├── docs/                                              architettura, compilazione ed esecuzione
├── logs/                                              registri di sessione (fuori da Git)
├── tools/                                             controllo di compilazione, sincronizzazione del firmware, strumenti condivisi
├── images/                                            banner e immagini di questo README
├── .github/                                           workflow di CI e modelli per issue e pull request
├── test.sh test.bat                                   eseguono i test
├── run.sh run.bat                                     avviano il programma
├── build-test.sh build-test.bat                       script di compilazione e test che non cambiano nulla nel repository
├── urtc.project.json                                  manifesto: versione, ruolo, maturità e comando di compilazione
├── CHANGELOG.md                                       che cosa è cambiato in ogni versione
├── SECURITY.md SUPPORT.md LICENSE                     politica di sicurezza, supporto e licenza
├── CONTRIBUTING.md CODE_OF_CONDUCT.md                 come contribuire e codice di condotta
├── .gitattributes .gitignore                          impostazioni di Git
├── build_exe.sh build_exe.bat                         programma autonomo (PyInstaller)
├── bump.py bump_version.py bump_manifest_version.py   script che alzano la versione
├── requirements*.txt requirements*.lock               dipendenze, con i loro blocchi
├── mypy.ini pytest.ini ruff.toml                      impostazioni di tipi, test e lint
├── urtc_config.json.example                           esempio delle impostazioni hardware e della lingua
├── urtc_i18n.lock.json                                blocco dei file di lingua generati
└── NOTICE LICENSE.md                                  avviso di copyright e licenza della documentazione
```

</details>

L'elenco annotato di ogni file sorgente, una riga per file, è in [docs/SOURCE_MAP.md](docs/SOURCE_MAP.md).

## 🗺️ Roadmap e limiti noti

**Stato:** il calcolo di CRC32 e HMAC-SHA256 in questo strumento è stato
verificato byte per byte contro l'implementazione C stessa del
bootloader, e il packing dei frame SocketCAN è stato verificato contro
il layout `struct can_frame` di Linux con un test di
packing/unpacking andata e ritorno. Il flasher è stato provato al banco con una scheda reale via USB-CAN; ciò che è cambiato da allora è stato provato solo contro `MockCAN`, un bootloader simulato. Tratta il primo vero tentativo di flash con la cautela che daresti a qualsiasi nuovo strumento che parla con un bootloader: tieni a portata di mano il JTAG come ripiego.

## 🌍 Lingue

Il README e i testi esistono in inglese, spagnolo, francese, italiano, tedesco, cinese, giapponese e portoghese europeo.

## 🔗 Progetti correlati

URTC è fatto di repository indipendenti, ciascuno con la propria versione, i propri test e il proprio README. Ecco la famiglia, per gruppi:

* **URTC Tool Platform:**
  * [URTC](https://github.com/JuanenRac/URTC) - firmware della scheda della testa utensile (25 profili utensile, bootloader CAN) e riferimento del protocollo CAN.
  * [URTC-COMMON](https://github.com/JuanenRac/URTC-COMMON) - il protocollo CAN scritto una sola volta come dati (specifica, tabelle generate, vettori di conformità) e il codice condiviso dai programmi.
  * **URTC-FLASHER** (questo repository) - strumento desktop che aggiorna il firmware della scheda via CAN o via SWD/JTAG.
  * [URTC-GATEWAY](https://github.com/JuanenRac/URTC-GATEWAY) - gateway davanti al bus CAN: lascia passare solo gli identificatori di un elenco, ne limita la frequenza e chiede una chiave di sessione.
  * [URTC-SMART-RACK](https://github.com/JuanenRac/URTC-SMART-RACK) - logica C indipendente dall'hardware e protocollo di comandi per un portautensili con preriscaldamento e tracciamento del ciclo di vita.
  * [URTC-TESTER](https://github.com/JuanenRac/URTC-TESTER) - tester desktop del bus CAN in tempo reale che mostra i comandi e la telemetria del profilo utensile segnalato da una scheda.
  * [URTC-VISION-TOOL](https://github.com/JuanenRac/URTC-VISION-TOOL) - protocollo di frame del sensore in C e un companion Python termico/RGB per una testa utensile di ispezione.
  * [URTC-WEB-STUDIO](https://github.com/JuanenRac/URTC-WEB-STUDIO) - app per browser che programma e collauda la scheda via Web Serial e SLCAN, senza installare nulla.
* **Ecosystem Operations:**
  * [URTC-DEVTOOLS](https://github.com/JuanenRac/URTC-DEVTOOLS) - gli strumenti di repository condivisi della famiglia come un insieme versionato, con un file di lock che distingue una copia modificata da una rimasta indietro.
  * [URTC-DOCS](https://github.com/JuanenRac/URTC-DOCS) - architettura, interfacce, base di sicurezza e catalogo generato dell'ecosistema, più gli strumenti che confrontano tutti i repository.
  * [URTC-UPDATER](https://github.com/JuanenRac/URTC-UPDATER) - strumento desktop che rileva, installa e aggiorna i repository della famiglia URTC, un'azione esplicita alla volta.

**Progetti fratelli (indipendenti, con la stessa base e gli stessi strumenti):**

* **[HYDRA-UMC-DOCS](https://github.com/JuanenRac/HYDRA-UMC-DOCS)** - progetto fratello: il centro di documentazione di HYDRA-UMC, un ecosistema indipendente che condivide base e strumenti con questo
* **[ARMOR-DOCS](https://github.com/JuanenRac/ARMOR-DOCS)** - progetto fratello: il centro di documentazione di A.R.M.O.R., l'ecosistema di sicurezza, anch'esso indipendente e sulla stessa base
* **[JuanenRac](https://github.com/JuanenRac/JuanenRac)** - il profilo e il pannello di stato di tutti gli ecosistemi

## 📚 Documentazione

- **[docs/WINDOW_GUIDE.md](docs/WINDOW_GUIDE.md)** — una guida alla finestra con immagini: la finestra principale, la guida e la finestra di aggiornamento.
- **[CONTRIBUTING.md](CONTRIBUTING.md)** — stack tecnologico e linee guida di codifica per una pull request.
- **[CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md)** — gli standard di comportamento attesi in questa comunità.
- **[SECURITY.md](SECURITY.md)** — come segnalare una vulnerabilità, e le reali aree di attenzione sulla sicurezza di questo progetto.
- **[SUPPORT.md](SUPPORT.md)** — dove porre domande e segnalare bug.
- **[LICENSE.md](LICENSE.md)** — la licenza propria di questo progetto.

## 🤝 Contribuire e comunità

* Prima di una pull request esegui `URTC_CI=1 python tools/ci_validate.py`: deve passare. Vedi [CONTRIBUTING.md](CONTRIBUTING.md) e il [codice di condotta](CODE_OF_CONDUCT.md).
* Il README esiste in otto lingue: una modifica del testo si fa in tutti e otto i file, e le sezioni condivise con altri repository le scrive `tools/readme_sections.py` di URTC-COMMON.
* Una modifica al protocollo CAN parte da URTC-COMMON (`spec/can_protocol.json`) e arriva in questo repository tramite la copia verificata.
* Non descrivere come funzionante su una scheda ciò che è stato solo compilato.
* Segnala una vulnerabilità in privato: [SECURITY.md](SECURITY.md). Domande, idee e segnalazioni: electrohobby3d@gmail.com ([SUPPORT.md](SUPPORT.md)).

## 👤 AUTORE

**JuanenRac** (Electro Hobby 3D)
📧 electrohobby3d@gmail.com
📺 [youtube.com/@electrohobby3d](https://youtube.com/@electrohobby3d)

## 📜 LICENZA

Licenza: **GPL-3.0-or-later** per il codice sorgente, **CC BY-SA 4.0** per questa
documentazione - vedi `LICENSE` in questo repository, o la sezione
"Licenza e Note sul Copyright" alla fine di questo documento.

URTC Flasher è (c) 2026 JuanenRac (Electro Hobby 3D). Questo avviso
deve essere incluso in qualsiasi distribuzione di questo progetto o
lavoro derivato.

Questo progetto consiste di codice sorgente e propria documentazione,
resi disponibili sotto licenze diverse - ciascuna adatta a ciò che
effettivamente copre:

1. Il codice sorgente (`urtc_flasher.py` e ogni modulo `flasher_*.py`)
   e qualsiasi binario compilato a partire da esso tramite
   `build_exe.bat`/`build_exe.sh` sono disponibili sotto la
   **GNU General Public License v3.0 o successiva (GPL-3.0-or-later)**. Testo completo su
   https://www.gnu.org/licenses/gpl-3.0.html.

2. La documentazione (questo README e le proprie traduzioni -
   `README_spa.md`, `README_ita.md`, `README_fra.md`, `README_deu.md`,
   `README_zho.md`, `README_jpn.md`, `README_por.md`)
   è disponibile sotto **Creative Commons Attribution-ShareAlike 4.0
   International (CC BY-SA 4.0)**. Testo completo su
   https://creativecommons.org/licenses/by-sa/4.0/.

Questo strumento è il compagno di flashing CAN-OTA/SWD-JTAG del
progetto [URTC (Universal Robot Tool Controller)](https://github.com/JuanenRac/URTC)
- vedi il repository proprio di quel progetto per il firmware della
scheda, i design hardware, e la documentazione completa del protocollo
contro cui lavora questo strumento. Il firmware proprio di URTC è
GPL-3.0-or-later e i suoi design hardware sono CERN-OHL-S v2; la licenza propria
di questo strumento qui non si estende a quel progetto separato, e
viceversa. Esiste anche un'alternativa basata sul web che copre terreno
simile su
[URTC Web Studio](https://github.com/JuanenRac/URTC-WEB-STUDIO).

Se costruisci su questo progetto, tieni presente la separazione delle
licenze: le modifiche al codice dovrebbero rimanere GPL-3.0-or-later, i derivati
della documentazione dovrebbero rimanere CC BY-SA - ciascuno con
attribuzione a questo progetto e al suo autore.
