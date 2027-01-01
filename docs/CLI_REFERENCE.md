# URTC-FLASHER — CLI Reference

`urtc_flasher.py` defaults to the windowed Qt Quick deck (double-click, or
run with no arguments). Passing `--cli` switches to the headless
argparse mode documented here — checked directly against `sys.argv`
*before* any window code is imported, so `--cli` mode works on a genuinely
headless machine (CI runner, production-line bench, a Linux box with no
display) with no Qt dependency at all. The CLI only
covers the CAN-OTA update path (sections 1-3 of the GUI: trigger the
bootloader, HMAC-sign and transfer a firmware image, verify); the
SWD/JTAG full-chip programming path is deliberately GUI-only. Every
example below was captured from a real run of the installed script — not
written from memory.

## Qt Quick diagnostic surface

Running `python urtc_flasher.py` with no arguments opens the Qt Quick command deck.
Its **Advanced diagnostics** card can detect whether `pyOCD` and
`STM32CubeProgrammer` are installed and can enumerate USB debug probes using
their existing read-only listing commands. This is deliberately not an SWD
programming interface: the scan neither connects to a target chip nor erases,
writes or resets one. Full-chip programming is a separate panel of the deck.

After a normal active CAN connection, the deck's **Board snapshot** action
uses only documented query frames to collect the board version, CAN error
counters, expansion type, MLX variant and peripheral information. It never
writes configuration, firmware or option bytes. It is unavailable in
listen-only mode because these protocol queries require a response from the
board.

The non-versioning build check also extracts every `uiText("KEY")` call from
the QML deck and requires that key in all eight shipped language files. It
checks localization coverage without launching Qt or opening a transport.

## Usage

```
$ python urtc_flasher.py --cli -h
usage: urtc_flasher.py --cli [-h]
                             [--transport {serial,socketcan,python-can,mock}]
                             [--port PORT] --file FILE [--no-trigger]
                             [--force] [--version MAJOR.MINOR[.PATCH]]
                             [--allow-downgrade] [--mock-fail REASON]
                             [--scenario FILE] [--seed N] [--evidence-dir DIR]

Headless URTC CAN OTA firmware update (no GUI).

options:
  -h, --help            show this help message and exit
  --transport {serial,socketcan,python-can,mock}
                        Serial/SLCAN (default, all platforms), SocketCAN
                        (Linux only), python-can (PCAN, Kvaser, gs_usb ...;
                        needs the python-can package), or mock (simulated in-
                        memory bootloader, for testing this tool's own logic -
                        not for use against a real board)
  --port PORT           Serial port (e.g. COM3 or /dev/ttyACM0) for
                        --transport serial, interface name (e.g. can0) for
                        --transport socketcan, or <interface>:<channel> (e.g.
                        pcan:PCAN_USBBUS1) for --transport python-can. Not
                        needed for --transport mock.
  --file FILE           Firmware .bin file to flash
  --no-trigger          Skip the 0x7F0 bootloader-entry trigger - use this if
                        the board is already sitting in the bootloader (fresh
                        JTAG flash, or no valid application currently present)
  --force               Flash even if the file fails the plausibility check
  --version MAJOR.MINOR[.PATCH]
                        Version of the firmware file, for an image that has no
                        .manifest.json and no version in its name (never
                        guessed); the optional patch is sent only to a
                        bootloader that reads it
  --allow-downgrade     Send CAN_ID_AUTHORIZE_DOWNGRADE (0x7FD) before ending
                        the update, bypassing the bootloader's own anti-
                        rollback check for this attempt only - use to
                        deliberately revert to an older, still-signed release.
                        Off by default.
  --mock-fail REASON    With --transport mock: simulate a verify failure with
                        this VERIFY_FAIL_REASON_* value (e.g. 0x03 for HMAC
                        mismatch) instead of a successful update. Ignored for
                        real transports.
  --scenario FILE       With --transport mock: a bus scenario (urtc-
                        scenario/1) that makes the simulated bus lose, repeat,
                        reorder, delay or cut frames, or the bootloader go
                        silent or refuse. Off unless given; never accepted
                        with a real adapter. The run writes an update report
                        and a urtc-evidence/1 record that say the bus was a
                        simulation.
  --seed N              With --scenario: the seed of the scenario for this run
                        (default: the one in the file).
  --evidence-dir DIR    With --scenario: the folder for the report and the
                        evidence record (default: the logs folder).
```

### Faults on the simulated bus: `--scenario`

`--transport mock --scenario FILE` puts a bus scenario between the program and
the in-memory bootloader (the format is described in
[`BUS_SCENARIOS.md`](https://github.com/JuanenRac/URTC-COMMON/blob/main/docs/BUS_SCENARIOS.md)
of URTC-COMMON; the code is `urtc_can/bus_scenario.py`). Frames can be lost,
repeated, reordered, delayed, lost in bursts or cut short, and the bootloader
can stay silent or refuse. The run lives on a virtual clock: the timeouts of
the protocol count virtual seconds, so a lost frame costs no real waiting, and
the same scenario and seed give the same run. Whether the update succeeds or
fails, `flasher_scenario.py` writes the update report (not signed: this run
touches no key) and a `urtc-evidence/1` record next to it whose `transport`
is `mock:scenario:<name>` and whose `detail` says that the bus was a
simulation, with the seed and what the scenario did. The exit status is the
usual one (a scenario that is not valid, or one given with a real transport, is
a usage error, 2). `python -m urtc_can.bus_scenario generate --seed N` writes
test scenarios that combine the faults. A scenario can take frames away, repeat
or move them, but it cannot make the bootloader say that something worked.

`--transport mock` is a real, self-contained in-memory bootloader
simulator (`MockCAN` in `flasher_transports.py`) built for exercising
this tool's own protocol logic (retries, timeouts, page-ACK pacing, the
verify handshake) with no adapter and no board attached — every example
below uses it. `serial`/`socketcan`/`python-can` need real hardware (a USB-CAN
adapter, a brought-up SocketCAN interface, or an adapter python-can supports)
and are not demonstrated here.

Before any transport work, `--file` is checked with the same
plausibility check the GUI's own file picker applies
(`flasher_validation.py`): file exists and is non-empty, small enough for
the 112KB application slot, and its first 8 bytes decode as a plausible
Cortex-M vector table — an initial stack pointer that actually lands in
this chip's SRAM, and a reset-handler address that actually lands inside
the application flash slot (`0x08008000`-`0x08024000`), not the
bootloader's own slot. This repo ships real, already-built firmware
images under `firmware/` used as fixtures below — no synthetic/dummy
file was invented for these examples.

## Commands

### Success: `--transport mock --file <real .bin>`

```
$ python urtc_flasher.py --cli --transport mock --file firmware/URTC_MAIN_FIRMWARE_v0.3.3.bin
Firmware: firmware/URTC_MAIN_FIRMWARE_v0.3.3.bin (73476 bytes) - looks valid
Image digest verified: 52a0fcd33ef5eb227beda253240663ba87a5167533bce691a1bd6aa76f8eb69e
Using the mock transport - nothing here is touching real hardware.
Connected via mock.
Installed v0.2 -> new v0.3.3.
Sending bootloader-entry trigger (0x7F0)...
  Manifest: version=0.3.3, build_date=2026-10-11T11:36:36Z
  Manifest SHA-256 matches this file.
Using the signature published in the manifest (key: dev).
NOTE: signed with the PUBLIC development key - only boards whose bootloader was built with that same key accept it.
Firmware: firmware/URTC_MAIN_FIRMWARE_v0.3.3.bin
  size: 73476 bytes (71.8 KB)
  CRC32: 0xF7B03747
  HMAC-SHA256: 73f168d0823552b798dc6b8f6b1c981bc4c13a5eacfd9c67af7e336e19719028
  HardwareID: 0x0303CC01
Sending start-update (0x7F1)...
  status: Erasing backup slot
  status: Receiving firmware data
Sending HMAC signature (4x 0x7F7)...
Sending firmware data...
  page 1/36 written and acked (0.40s, 5.0 KB/s)
  ...
  (last partial page 35: the bootloader writes and acknowledges it only when the end of the update arrives, so it is not waited for here)
  page 36/36 written and acked (0.62s, 2.8 KB/s)
Transfer complete: 73476 bytes in 16.8s (4.3 KB/s average, 0 page-ACK retries)
Sending end-update / verify (0x7F4)...
Verifying and copying to main slot (this can take a while)...
  status: Verifying (size/CRC32/signature/HardwareID)
  status: Verify OK - jumping to new firmware
Update verified OK - board is resetting into new firmware.
SUCCESS: firmware update complete.
$ echo $?
0
```

(The 36 page lines are shown collapsed to the first and the last one; every one was real in the
actual run. The mock board reports an installed version of 0.2 and no patch number (like a board that predates it), so the log shows `Installed v0.2 ->
new v0.3.3` (the image's own version, patch included); against a real board the installed version is the one the board answers, as major.minor.patch when it sends its patch (frame 0x7E9). The patch is only compared when both sides carry one, and it goes into the end-of-update frame only towards a bootloader that announced it reads it. If a
`urtc_config.json` is present, the CLI also logs which of its fields override the built-in values, as
its first line.)

### Real failure path: `--mock-fail`

`--mock-fail` drives `MockCAN` to report a real bootloader verify
failure (a `VERIFY_FAIL_REASON_*` code from `CANBUS.TXT`) instead of
success, after a real, complete page-by-page transfer — this is the
actual failure-reporting code path, not a simulated short-circuit:

```
$ python urtc_flasher.py --cli --transport mock --file firmware/URTC_MAIN_FIRMWARE_v0.3.3.bin --mock-fail 0x03
...
Sending firmware data...
  page 1/36 written and acked (0.41s, 4.9 KB/s)
  ...
  (last partial page 35: the bootloader writes and acknowledges it only when the end of the update arrives, so it is not waited for here)
  page 36/36 written and acked (0.36s, 4.9 KB/s)
Transfer complete: 73476 bytes in 15.8s (4.5 KB/s average, 0 page-ACK retries)
Sending end-update / verify (0x7F4)...
Verifying and copying to main slot (this can take a while)...
  status: Verifying (size/CRC32/signature/HardwareID)
  status: Verify FAILED - main slot untouched - signature check failed (not signed with a key this board trusts, or the image arrived altered)
FAILED: Bootloader reported failure: Verify FAILED - main slot untouched - signature check failed (not signed with a key this board trusts, or the image arrived altered)
$ echo $?
1
```

### Real error path: a firmware file that fails the plausibility check

Passing this repo's own real bootloader image (`URTC_MAIN_BOOTLOADER_v0.3.8.bin`)
as if it were an application image is rejected *before* any transport
work starts — its real reset-handler address (`0x08000785`) genuinely
falls outside the application slot, because it's a real bootloader
image, not a corrupted or synthetic one:

```
$ python urtc_flasher.py --cli --transport mock --file firmware/URTC_MAIN_BOOTLOADER_v0.3.8.bin
Firmware: firmware/URTC_MAIN_BOOTLOADER_v0.3.8.bin (18244 bytes) - reset handler (0x08000785) doesn't point inside the application slot (0x08008000-0x08024000) - this looks like a bootloader image, not an application image, or an image built for the other target (main board vs. expansion slave). A CAN-OTA update only ever writes to the application slot, so this file can't go through this path regardless of size - use the SWD/JTAG section instead if you actually need to update the bootloader.
Refusing to flash a file that fails the plausibility check (pass --force to override).
$ echo $?
2
```

`--force` overrides this and proceeds anyway (real run on a bench with a signing key configured,
truncated after a few real transferred pages — the mock bootloader has no opinion on
image *content*, only the local plausibility check does):

```
$ python urtc_flasher.py --cli --transport mock --file firmware/URTC_MAIN_BOOTLOADER_v0.3.8.bin --force --no-trigger
Firmware: firmware/URTC_MAIN_BOOTLOADER_v0.3.8.bin (18244 bytes) - reset handler (0x08000785) doesn't point inside the application slot (0x08008000-0x08024000) - this looks like a bootloader image, not an application image, or an image built for the other target (main board vs. expansion slave). A CAN-OTA update only ever writes to the application slot, so this file can't go through this path regardless of size - use the SWD/JTAG section instead if you actually need to update the bootloader.
Image digest verified: 9176c0ebb31da2bb6678884fa2c9a3d68e0153c2683de69b257ae344af18cc67
Using the mock transport - nothing here is touching real hardware.
Connected via mock.
  Manifest: version=0.3.8, build_date=2026-10-11T11:36:36Z
  Manifest SHA-256 matches this file.
No published signature - signing locally with the master key from urtc_config.json.
Firmware: firmware/URTC_MAIN_BOOTLOADER_v0.3.8.bin
  size: 18244 bytes (17.8 KB)
  CRC32: 0xC3A4FDE3
  HMAC-SHA256: 018cdad0f22b0d3836bedb127a58b4a5cc52cb105e6cba8e39ef1e736c8f184d
  HardwareID: 0x0303CC01
Sending start-update (0x7F1)...
  status: Erasing backup slot
  status: Receiving firmware data
Sending HMAC signature (4x 0x7F7)...
Sending firmware data...
  page 1/9 written and acked (0.40s, 5.0 KB/s)
  page 2/9 written and acked (0.40s, 5.0 KB/s)
  ...
```

(`--no-trigger` here really does skip the `Sending bootloader-entry
trigger (0x7F0)...` line seen in the earlier examples.)

### Real error path: a missing/unreadable file

The same plausibility check catches an unreadable path with an honest,
OS-reported reason (wording below is Windows/`OSError`-locale-dependent;
the shape of the message — `can't read file: <OSError>` — is not):

```
$ python urtc_flasher.py --cli --transport mock --file firmware/DOES_NOT_EXIST.bin
Firmware: firmware/DOES_NOT_EXIST.bin (0 bytes) - can't read file: [WinError 2] El sistema no puede encontrar el archivo especificado: 'firmware/DOES_NOT_EXIST.bin'
Refusing to flash a file that fails the plausibility check (pass --force to override).
$ echo $?
2
```

### Real error path: `--transport serial`/`socketcan` without `--port`

```
$ python urtc_flasher.py --cli --transport serial --file firmware/URTC_MAIN_FIRMWARE_v0.3.3.bin
ERROR: --port is required for --transport serial/socketcan/python-can.
$ echo $?
2
```

### Real error path: missing required `--file`

```
$ python urtc_flasher.py --cli --transport mock
usage: urtc_flasher.py --cli [-h]
                             [--transport {serial,socketcan,python-can,mock}]
                             [--port PORT] --file FILE [--no-trigger]
                             [--force] [--version MAJOR.MINOR[.PATCH]]
                             [--allow-downgrade] [--mock-fail REASON]
                             [--scenario FILE] [--seed N] [--evidence-dir DIR]
urtc_flasher.py --cli: error: the following arguments are required: --file
$ echo $?
2
```

## The history of the evidence: `--history FOLDER`

`python urtc_flasher.py --history FOLDER [--json]` lists the evidence records (`urtc-evidence/1`) found in the `.json` and `.jsonl` files of a folder, newest
first: the time, the kind, the outcome, the tool, the board and the versions before and after, and the file. Each record is checked on the way: one that was
edited after it was written (its digest no longer matches), a file that is not JSON or a record of another format is listed as `NOT VALID` with what is wrong.
The update report that the flasher writes next to its evidence (`urtc_update_report_<time>.json`) and the result record of the tester are not evidence: they are
recognized by their shape, counted apart as "other records" and listed below the list by name and type (and under `others` with `--json`), never as `NOT VALID`.
It opens no bus and changes nothing. Exit codes: `0` every record is valid (other records never make it fail), `1` one fails its check, `2` the folder does not exist. `--json` prints the list with
its summary (counts by outcome and kind, first and last time) as one document. The tester and the updater have the same view (`history` and `evidence --history`).

### Checking an image and printing the plan: `--check-only`

`python urtc_flasher.py --cli --check-only --file IMAGE [--version V] [--no-trigger] [--force] [--json]` checks an image and prints the plan of the update **without opening any bus, asking for a port or sending a frame**. It runs the checks the update runs before it sends anything (the plausibility of the file, the header inside the image, the manifest, the digest published next to it, the `.imgsig` record, the release signature, a signature to send and the version of the image) and lists the steps of the protocol in order: the restart into the bootloader (left out with `--no-trigger`), the start of the update, the signature of the image (the Ed25519 record in eleven frames and, for bootloaders of the earlier generation, the HMAC in four), the data page by page, the end of the update with the CRC32 and the version, and the result of the bootloader. It also prints the size, the SHA-256, the CRC32 and the number of data frames. `--json` prints the same as one document (`urtc-flash-plan/1`, the same text for the same file). Exit `0` when the flasher would go on to open a bus with this image and `2` when it would refuse it (a file that fails the plausibility check is let through with `--force`, as in the update; a digest that does not match, a missing or an empty file never is). It does not say that the update would succeed (that depends on the board and its version rule). It does not go with `--scenario`, `--seed` or `--evidence-dir`.

### Signing the evidence and trusting keys

The evidence record of an update (and of a run against a simulated bus) can carry an Ed25519 signature, made with the key of the user. It is **off by default**: `"sign_evidence": true` in the config file turns it on (anything other than the plain value `true` keeps it off) and `"record_key_file": "PATH"` names the file with the key (empty: `~/.urtc-keys/records_ed25519.key`, or the file named by `URTC_RECORD_KEY_FILE`). The key is never printed, logged or put in a record. If signing is on and fails (an unreadable key file) **no evidence file is written** and the log says why; the update report is written all the same. This is not `sign_update_reports`, which signs the update report and is on by default.

The deck has a check box that turns the switch on and off (it saves `sign_evidence` to the config file). `--history` checks every signature. `--public-key HEX` (the 64-digit public key you trust) tells a good signature by another key apart and makes the exit code `1`; a signature that does not match also makes it `1`. A reader keeps a **trust store** in its configuration: `"trusted_keys": {"alias": "<public key, 64 hexadecimal digits>"}` (the tester and the flasher in their config file, the updater in its settings). It holds public keys only, never a seed; an alias is 1 to 40 letters, digits, spaces or `._@-`, and an entry that is not a public key is left out, named in a warning without its value, and therefore not trusted. With a store the history and the report say, for a good signature, `Signed by <alias>` when the key is in the store and `Valid signature, unknown key` when it is not, and `SIGNATURE NOT VALID` when the signature fails. An unknown key is shown and does not fail the status; a signature that fails does. A public key given on the command line (`--public-key`) wins over the store: the reader said exactly which key to believe, and a signature by any other key is then `Signed by another key` and fails the status. The History window of each program has a Signature column with the same words.

## Exit codes

Documented directly in `run_cli()`'s own docstring in `urtc_flasher.py`:

| Code | Meaning |
|------|---------|
| `0` | success |
| `1` | protocol/connection error (a `FlashError`/`SLCANError`/`SocketCANError`/`PythonCANError`, or any other unexpected exception, during the actual transport/flash attempt) |
| `2` | bad arguments or an invalid firmware file (missing `--port`, an unavailable transport, a file that fails the plausibility check without `--force`) |
| `130` | cancelled (Ctrl+C) |

## Without hardware

A virtual board stands in for the adapter and the board: start `python -m urtc_can.virtual_board` and give its serial URL to `--port` with `--transport serial` (for example `--port socket://127.0.0.1:7777`). The window lists the URLs named in the environment variable `URTC_VIRTUAL_PORT` (comma separated) next to the real ports. The virtual board answers like a board, application and bootloader; it is a model written from the protocol description and does not replace a trial on a real board. To try the program against the real receive path of the firmware instead, start it with `python -m urtc_can.virtual_board --firmware-repo ../URTC` (a checkout of the URTC repository and a host C compiler, or WSL on Windows).

## GUI

Running `urtc_flasher.py` with no arguments (or double-clicking it) opens
the Qt Quick deck instead — the main window covering both the CAN-OTA update flow shown above and the
GUI-only SWD/JTAG full-chip programming section, with a language
selector (the CLI itself stays English-only).

## Optional functions panel

`"optional_functions_panel": true` in the config file (anything other than the plain value `true` keeps it hidden; it is **off by default**) shows a panel in the CAN-OTA window with a check box, never ticked at start, for the emergency stop following of a tool head, and a button that writes it. The button asks the head for its stored functions first and changes only that one, so the others keep their value; a head that does not answer is left as it is and the log says so. Without the tick the button switches the function off. The stored switch acts after the next power-up. A flash never writes it: the panel is the only place of the flasher that sends the identifier `0x1AE`. The panel can also write the silence of the master that makes a ready head stop (a second check box, never ticked at start, a field for the milliseconds, 0 for the default of 100 ms or 40 to 500, and a confirmation that is spent by every attempt and dropped when the value changes); it is written with the eight-byte form of `0x1AE`, carrying over the stored switches of both bytes, only after the head answered the query of its stored state, and never during a flash. A value outside the limits is refused before anything is sent. A button reads the silence in force and the stored one without writing anything. A head with an older firmware has no such form: the log says so and nothing is written. This is not a certified safety function and never replaces a hardware emergency stop. Nothing of it has run against a real board.

## Workshop tools

Two small scripts of `tools/` make a signed command of the bootloader and print it as SLCAN lines; they send nothing, they need no adapter and they are not part of the window or of `--cli`. Both take `--key-file` (a file with the 32-byte seed, 64 hexadecimal digits or the raw bytes; the private key is never looked for anywhere else), `--uid W0,W1,W2` (the 96-bit unique ID of the head), `--current-serial HEX` (the serial the head answers with now) and `--counter N` (higher than the counter the head stores; 1 or more for the first). Without `--yes` they only describe what they would make and exit with 2; with it they print the lines to put on the bus and the answer to expect. Only a bootloader built for the command, whose trust table holds the public half of the key, obeys it.

* `python tools/serial_command.py --key-file KEY --uid W0,W1,W2 --current-serial HEX --serial HEX --counter N --yes` programs the serial number of one bootloader (`--serial` is the new one: not 0 and not FFFFFFFF).
* `python tools/version_compat_command.py --key-file KEY --uid W0,W1,W2 --current-serial HEX --mode strict|accept_patchless --counter N --yes` sets how a head reads an image without a patch number. `python tools/version_compat_command.py --query` prints the single line that asks for the state without changing it and needs no key; a bootloader without the feature answers nothing.
