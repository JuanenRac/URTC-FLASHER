# =============================================================================
# URTC Flasher - Configuration, language/translation loading, and protocol
# constants shared by every other module in this project
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
from urtc_ui import DEFAULT_LANGUAGE, LANGUAGES
import sys
import os
import json
import re

from urtc_can import protocol, self_update

# =============================================================================
# Protocol constants - must match bootloader_common.h exactly
# =============================================================================
CAN_ID_ENTER_BOOTLOADER = protocol.CAN_ID_ENTER_BOOTLOADER
CAN_ID_START_UPDATE     = protocol.CAN_ID_START_UPDATE
CAN_ID_DATA             = protocol.CAN_ID_DATA
CAN_ID_PAGE_ACK         = protocol.CAN_ID_PAGE_ACK
CAN_ID_END_UPDATE       = protocol.CAN_ID_END_UPDATE
CAN_ID_STATUS           = protocol.CAN_ID_STATUS
CAN_ID_HEARTBEAT        = protocol.CAN_ID_HEARTBEAT
CAN_ID_HMAC_CHUNK       = protocol.CAN_ID_HMAC_CHUNK

# Expansion slave chip's own OTA relay - same overall flow as the main
# board's own 0x7F0-0x7F7 above, but reached via the I2C link bridge
# this board already bit-bangs to the slave, not a direct CAN peripheral
# on the slave chip itself (it has none) - see CANBUS.TXT's own
# 0x210-0x219 section for the full protocol. No page-ACK equivalent
# exists here (0x213's own I2C write either completes or fails
# synchronously within that same transaction, no separate confirmation
# needed the way a real CAN write-and-forget does) - see
# flash_slave() in flasher_protocol.py for how progress is tracked
# instead (polling 0x216).
CAN_ID_SLAVE_ENTER_BOOTLOADER = protocol.CAN_ID_SLAVE_ENTER_BOOTLOADER
CAN_ID_SLAVE_START_UPDATE     = protocol.CAN_ID_SLAVE_START_UPDATE
CAN_ID_SLAVE_DIGEST_CHUNK     = protocol.CAN_ID_SLAVE_DIGEST_CHUNK   # the frames carry the SHA-256 of the image
CAN_ID_SLAVE_RECORD_CHUNK     = protocol.CAN_ID_SLAVE_RECORD_CHUNK  # the 76-byte Ed25519 record of the slave image, 11 frames
CAN_ID_SLAVE_DATA             = protocol.CAN_ID_SLAVE_DATA
CAN_ID_SLAVE_END_UPDATE       = protocol.CAN_ID_SLAVE_END_UPDATE
CAN_ID_SLAVE_STATUS           = protocol.CAN_ID_SLAVE_STATUS
CAN_ID_SLAVE_PROGRESS         = protocol.CAN_ID_SLAVE_PROGRESS
CAN_ID_SLAVE_VERSION_RESP_1   = protocol.CAN_ID_SLAVE_VERSION_RESP_1
CAN_ID_SLAVE_VERSION_RESP_2   = protocol.CAN_ID_SLAVE_VERSION_RESP_2
CAN_ID_SLAVE_VERIFY_FAIL_REASON = protocol.CAN_ID_SLAVE_VERIFY_FAIL_REASON  # only meaningful right after CAN_ID_SLAVE_STATUS reports STATUS_VERIFY_FAIL (0x05) - same VERIFY_FAIL_REASONS values below as the main board's own 0x7F5
CAN_ID_QUERY_VERSION    = protocol.CAN_ID_QUERY_VERSION
CAN_ID_VERSION_RESPONSE = protocol.CAN_ID_VERSION_RESPONSE
CAN_ID_QUERY_FRAM_STATE = protocol.CAN_ID_FRAM_QUERY  # Query the FM24CL64B's recovered state (application-side, not the bootloader)
CAN_ID_FRAM_STATE_RESP = protocol.CAN_ID_FRAM_STATE_RESP   # Answers CAN_ID_QUERY_FRAM_STATE, also sent after an erase
CAN_ID_ERASE_FRAM = protocol.CAN_ID_ERASE_FRAM        # Magic-payload erase - see ERASE_FRAM_MAGIC below
CAN_ID_SET_EXPANSION_TYPE = protocol.CAN_ID_SET_EXPANSION_TYPE  # Sets/persists which CONN_EXPANSION variant is installed
CAN_ID_EXPANSION_TYPE_RESP = protocol.CAN_ID_EXPANSION_TYPE_RESP  # Query, or the response to setting it - see EXPANSION.TXT
CAN_ID_SET_MLX_VARIANT = protocol.CAN_ID_SET_MLX_VARIANT  # Sets/persists which MLX9064x family member is installed
CAN_ID_MLX_VARIANT_RESP = protocol.CAN_ID_MLX_VARIANT_RESP  # Query, or the response to setting it - see CANBUS.TXT
CAN_ID_SET_FREE_TOOL = protocol.CAN_ID_SET_FREE_TOOL  # Sets/persists free_tool_selection - see EEPROM.TXT section 5
CAN_ID_FREE_TOOL_CONFIG_RESP = protocol.CAN_ID_FREE_TOOL_CONFIG_RESP  # Query, or the response to setting it - carries raw ID-jumper reading too
CAN_ID_SET_DEVICE_SERIAL = protocol.CAN_ID_SET_DEVICE_SERIAL  # Sets/persists device_serial_number - see EEPROM.TXT section 6
CAN_ID_PERIPHERAL_INFO_RESP = protocol.CAN_ID_PERIPHERAL_INFO_RESP  # Query, or the response to setting it - carries peripheral type too

# Index in this list matches the value URTC actually stores (0-6) - see
# EXPANSION.TXT for what each configuration is.
EXPANSION_BOARD_TYPES = [
    "0 - None installed",
    "1 - Basic, TMC2209",
    "2 - Basic, TMC5160A",
    "3 - Advanced, TMC2209 + STM32F303CBT6",
    "4 - Advanced, TMC5160A + STM32F303CBT6",
    "5 - Basic, ADS1115 only (direct connection)",
    "6 - Basic, MLX9064x only (direct connection)",
]

# Index in this list matches MLX_VARIANT_* on the board (0-3) - see
# EEPROM.TXT section 6 and CANBUS.TXT's own 0x1A6/0x1A7. Only meaningful
# when expansion_board_type is 3, 4, or 6 (an Advanced variant, or the
# Basic+MLX9064x variant) - ignored by the firmware on every other
# expansion_board_type, since there's no MLX9064x sensor to configure.
# 0 deliberately means "no sensor configured" rather than defaulting to
# any real sensor - a physically-populated MLX90640 needs this set
# explicitly, same one-time hardware-configuration step
# expansion_board_type itself already requires.
MLX_SENSOR_VARIANTS = [
    "0 - None installed",
    "1 - MLX90640 (32x24)",
    "2 - MLX90641 (16x12)",
    "3 - MLX90642 (32x24, onboard calc)",
]
ERASE_FRAM_MAGIC = protocol.MAGIC_ERASE_FRAM
CAN_ID_BOOTLOADER_VERSION_RESPONSE = protocol.CAN_ID_BOOTLOADER_VERSION_RESPONSE  # sent only by the bootloader, alongside 0x7F9, when it's the one answering
CAN_ID_BOOTLOADER_SIGNATURE_CHUNK = protocol.CAN_ID_BOOTLOADER_SIGNATURE_CHUNK  # the 76-byte Ed25519 record of the main-board image, 11 frames
CAN_ID_BOOTLOADER_KEY_ID = protocol.CAN_ID_BOOTLOADER_KEY_ID  # DLC=8 (optional): sent by a bootloader that holds a trusted Ed25519 key right after its 0x7F9 answer: the identifier of that key
CAN_ID_VERSION_PATCH_RESPONSE = protocol.CAN_ID_VERSION_PATCH_RESPONSE  # DLC=3 (optional): answering side, installed application PATCH (0xFF = unknown), flags (bit 0 = the bootloader reads the patch from the minor field of 0x7F4 / 0x214); sent right after 0x7F9 by boards that know their patch, never by older ones
PATCH_UNKNOWN = 0xFF
PATCH_FLAG = 0x80  # high byte of the 16-bit minor field of 0x7F4 / 0x214: 0x80 | PATCH (0-127), only towards a bootloader that announced support
CAN_ID_QUERY_ERROR_COUNTERS = protocol.CAN_ID_QUERY_ERROR_COUNTERS  # answered by whichever of the application or bootloader is currently running, same dual-answerable convention as CAN_ID_QUERY_VERSION
CAN_ID_ERROR_COUNTERS_RESPONSE = protocol.CAN_ID_ERROR_COUNTERS_RESPONSE  # DLC=2: TEC (Transmit Error Counter), REC (Receive Error Counter) - read directly from the CAN peripheral's own ESR register on the board's side
CAN_ID_AUTHORIZE_DOWNGRADE = protocol.CAN_ID_AUTHORIZE_DOWNGRADE  # authorizes the CURRENT update attempt only to install an older version, after 0x7F1 and before 0x7F4: 11 frames of the signed order, or the 4 fixed bytes for a bootloader that predates it (see CANBUS.TXT)
CAN_ID_READBACK = protocol.CAN_ID_READBACK  # bidirectional, distinguished by DLC: master sends any DLC to start, bootloader replies DLC=4 (total size) once then DLC=8 (raw data) repeatedly - see CANBUS.TXT
CAN_ID_READBACK_PAGE_ACK = protocol.CAN_ID_READBACK_PAGE_ACK  # sent to the bootloader after each 2048-byte page of readback data is safely received: DLC=4, big-endian page index

STATUS_NAMES = {
    0x01: "Listening",
    0x02: "Erasing backup slot",
    0x03: "Receiving firmware data",
    0x06: "Verifying (size/CRC32/signature/HardwareID)",
    0x07: "Copying backup into main slot",
    0x04: "Verify OK - jumping to new firmware",
    0x05: "Verify FAILED - main slot untouched",
    0xFF: "Error",
}

# Matches bootloader_common.h's VERIFY_FAIL_REASON_* defines exactly - present as
# a second byte on STATUS_VERIFY_FAIL (0x05) frames specifically, DLC=2
# instead of the usual DLC=1, so a failed update can say WHY rather than
# just THAT. Byte[0] is still 0x05 regardless, so any code that
# only reads that first byte keeps working unchanged.
VERIFY_FAIL_REASONS = {
    0x01: "incomplete transfer (the declared size or the signature did not all arrive)",
    0x02: "CRC32 mismatch (transfer corruption)",
    0x03: "signature check failed (not signed with a key this board trusts, or the image arrived altered)",
    0x04: "HardwareID mismatch (image built for different hardware)",
    0x05: "rollback rejected (older version than what's already installed)",
}

# THIS_HARDWARE_ID must match bootloader_common.h (master board) exactly,
# and SLAVE_HARDWARE_ID must match slaveboot_common.h (expansion slave)
# exactly, or every update this tool sends will be rejected (HardwareID
# mismatch). Signatures are not computed here - see the signing-key note
# below.
THIS_HARDWARE_ID = protocol.HARDWARE_ID_MAIN  # STM32F303CCT6, URTC board revision 1
SLAVE_HARDWARE_ID = protocol.HARDWARE_ID_SLAVE  # STM32F303CBT6, expansion slave chip - see slave_common.h's own THIS_HARDWARE_ID, verified against the real source rather than assumed to differ only in the last hex digit
# There is deliberately NO constant for the board firmware's version: the version written into the end-update frame is the real one of the image being sent (its manifest, the
# --version given, or the file name), never a default - an invented one made every later official image look older to the anti-rollback check.

# This tool's OWN version (shown in the banner and window title) - about the flasher script itself.
FLASHER_VERSION = "0.6.9"
FLASHER_AUTHOR = "JuanenRac"

# --- HMAC signing keys: none by default ---
# The URTC build signs every application image itself and publishes the
# signature next to it (<bin>.manifest.json "hmac_sha256" - see URTC
# docs/FIRMWARE_SIGNING.TXT). flasher_protocol.py sends that published
# signature, so this tool needs no key at all for official images.
# The only use for a key here is a self-built image (no manifest) on a bench
# board: set "hmac_key_hex"/"slave_hmac_key_hex" in this machine's own
# urtc_config.json (gitignored). Without it such an image is refused with a
# clear message instead of being signed with a made-up key that the
# bootloader is guaranteed to reject.
HMAC_KEY = None
SLAVE_HMAC_KEY = None

APP_MAX_SIZE = 112 * 1024
SLAVE_APP_MAX_SIZE = 54 * 1024  # matches STM32F303CBTx_SLAVEAPP.ld's own 54K main slot at 0x08005000 - verified against the real linker script, not assumed to match the main board's own 112K
FLASH_PAGE_SIZE = protocol.FLASH_PAGE_SIZE
BITRATE_DEFAULT_SLCAN_CODE = protocol.SLCAN_BITRATE_DEFAULT_CODE  # SLCAN's "Sx" bitrate codes: 8 = 1 Mbit/s, the speed of the bus of the tool heads
# Full standard SLCAN/Lawicel bitrate code table, for the bitrate selector
# and auto-detect (see FlasherGUI.auto_detect_bitrate). 1 Mbit/s is the
# default everywhere else in this file - the bus of the tool heads runs at
# 1 Mbit/s, with 500 kbit/s as the legacy speed of early boards - but a
# mis-set adapter or a non-standard board might need a different one.
SLCAN_BITRATES = [
    ("10 kbit/s", "0"), ("20 kbit/s", "1"), ("50 kbit/s", "2"),
    ("100 kbit/s", "3"), ("125 kbit/s", "4"), ("250 kbit/s", "5"),
    ("500 kbit/s", "6"), ("800 kbit/s", "7"), ("1 Mbit/s", "8"),
]
DEFAULT_BITRATE_LABEL = next(label for label, code in SLCAN_BITRATES if code == BITRATE_DEFAULT_SLCAN_CODE)

# Full-chip SWD/JTAG programming (see SWDFlasher below) - same two fixed
# addresses used throughout bootloader_common.h (MAIN_APP_ADDR) and the README's
# documented JTAG bring-up procedure.
BOOTLOADER_FLASH_ADDR = 0x08000000
APP_FLASH_ADDR = 0x08008000
BOOTLOADER_MAX_SIZE = 30 * 1024  # the bootloader's own code: its metadata page lives at 0x08007800 (bootloader_common.h), inside the 32 KB region, so code may not pass 0x7800

# Expansion slave chip's own SWD/JTAG addresses - genuinely different
# memory map from the main board's own above (this chip is a
# STM32F303CBT6, less flash than the main board's own STM32F303CCT6,
# and its own bootloader/app regions sit at different offsets) -
# verified against its own real linker scripts, not assumed to mirror
# the main board's own.
SLAVE_BOOTLOADER_FLASH_ADDR = 0x08000000  # matches STM32F303CBTx_SLAVEBOOT.ld's own 18K region
SLAVE_APP_FLASH_ADDR = 0x08005000  # matches STM32F303CBTx_SLAVEAPP.ld's own 54K main slot
SLAVE_BOOTLOADER_MAX_SIZE = 18 * 1024  # STM32F303CBTx_SLAVEBOOT.ld's 18K region, 0x08000000-0x08004800; the slave's metadata page starts there and the application at 0x08005000
# Verify this against `pyocd list --targets --name stm32f303` on the
# machine actually running this - STM32 coverage in pyOCD is broad, but
# this exact string wasn't confirmed against a live pyOCD install while
# writing this. If it's not found, `pyocd pack install stm32f303cc`
# (or the closest match `pyocd pack find` shows) pulls the CMSIS-Pack.
PYOCD_TARGET_NAME = "stm32f303cc"
# Same uncertainty and same fix as PYOCD_TARGET_NAME above, for the
# expansion slave chip instead - `pyocd pack install stm32f303cb` (or
# whatever `pyocd pack find stm32f303` actually shows) if this string
# turns out wrong.
SLAVE_PYOCD_TARGET_NAME = "stm32f303cb"
# STM32F303CBT6's own total flash: 128KB, half the main board's own
# STM32F303CCT6 (256KB) - same silicon family, smaller flash variant.
SLAVE_TOTAL_FLASH_SIZE = 0x20000

# firmware/ lives INSIDE tools/, not as a sibling - this keeps the whole
# tools/ folder self-contained. Someone who just wants to flash a board
# doesn't need the rest of the repo (schematics, 3D files, docs) - they can
# copy tools/ on its own (a USB stick, a shared network folder, wherever)
# and it still works, since the firmware it needs travels with it.
#
# sys.frozen / sys.executable handling: PyInstaller's --onefile mode
# extracts the bundled app into a temporary folder at runtime, and __file__
# inside that running code points into THAT temp folder, not to wherever
# the actual .exe sits on disk - so building the path from __file__ finds a
# firmware/ folder that doesn't exist (or worse, a stale one from a
# previous run, since PyInstaller doesn't always clean these up
# immediately). sys.executable, by contrast, is the real path to the
# running .exe itself, which is what "next to the exe" actually means.
if getattr(sys, "frozen", False):
    base_dir = os.path.dirname(sys.executable)
else:
    base_dir = os.path.dirname(os.path.abspath(__file__))
# what the person wrote or downloaded (settings, firmware, logs) stays when the program updates itself into a new folder
data_dir = str(self_update.data_dir(base_dir))
FIRMWARE_FOLDER = os.path.normpath(os.path.join(data_dir, "firmware"))
LOGS_FOLDER = os.path.normpath(os.path.join(data_dir, "logs"))
CONFIG_FILE_PATH = os.path.normpath(os.path.join(data_dir, "urtc_config.json"))
LANGUAGE_FOLDER = os.path.normpath(os.path.join(base_dir, "language"))
AVAILABLE_LANGUAGES = list(LANGUAGES)  # the list every URTC program shares (urtc_ui)


def evidence_signing_settings(config=None):
    """(enabled, key file) for the Ed25519 signature of the evidence records, from the config file.

    ``sign_evidence`` is off unless it is exactly ``true`` (a switch that is not clearly on is off); ``record_key_file`` names the file with the key seed
    (empty: the default of the family, ``~/.urtc-keys/records_ed25519.key`` or the file of ``URTC_RECORD_KEY_FILE``). The key is never read here, logged or printed.
    This is not ``sign_update_reports``, which signs the update report and is on by default."""
    from urtc_can import record_signing

    return record_signing.signing_settings(load_config() if config is None else config)


def trusted_keys_store(config=None):
    """(trust store, problems) from the config file: ``"trusted_keys": {"alias": "<public key, 64 hexadecimal digits>"}``. Public keys only; an entry that
    is not one is left out (so it is not trusted) and named in the problems, without its value."""
    from urtc_can import record_signing

    return record_signing.trust_store_from_config(load_config() if config is None else config)


def bus_health_thresholds(config=None):
    """The thresholds of the bus-health warnings from ``bus_health`` in urtc_config.json: ``tec_warn``, ``rec_warn`` and ``bus_off_warn`` (whole numbers from 1 to 255; a value
    outside keeps its default) and ``legacy_heads`` (names or serial numbers of the heads built for 500 kbit/s)."""
    from urtc_can import bus_health
    return bus_health.thresholds_from_config((load_config() if config is None else config).get("bus_health"))


def config_damaged() -> bool:
    """True when urtc_config.json is there but cannot be read as settings (a comma too many after a manual edit)."""
    if not os.path.isfile(CONFIG_FILE_PATH):
        return False
    try:
        with open(CONFIG_FILE_PATH, encoding="utf-8-sig") as f:
            return not isinstance(json.load(f), dict)
    except (OSError, ValueError, RecursionError):
        return True


def load_config():
    """Reads the same urtc_config.json that _load_config_overrides below
    already reads for its own technical keys (hardware_id, hmac_key_hex,
    etc.) - this just reads the whole file as a plain dict, so the
    language preference can live in the same file without needing a
    second config file per tool. Missing/broken file both fall back to
    an empty dict, same reasoning as _load_config_overrides' own
    fallback just below."""
    if not os.path.isfile(CONFIG_FILE_PATH):
        return {}
    try:
        with open(CONFIG_FILE_PATH, encoding="utf-8-sig") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, json.JSONDecodeError, UnicodeDecodeError):
        return {}


def save_config(updates):
    """Merges updates into the existing urtc_config.json and writes the
    result back - critically, this preserves whatever technical override
    keys (hardware_id, hmac_key_hex, memory-map values) a user may have
    already hand-edited into this file, rather than clobbering them when
    saving just the language preference. Written atomically (temp file +
    os.replace()) - a plain open(..., "w") would leave the real file
    truncated or half-written if the process was interrupted mid-write;
    os.replace() only ever swaps in a fully-written file.

    A damaged file is never overwritten (it holds the keys and board data typed by hand): a copy is left next to it and nothing is saved
    until the person repairs or removes it."""
    if config_damaged():
        try:
            with open(CONFIG_FILE_PATH, "rb") as source:
                content = source.read()
            with open(CONFIG_FILE_PATH + ".damaged", "wb") as copy:
                copy.write(content)
        except OSError:
            pass                                      # the file itself stays as it is anyway
        return False
    current = load_config()
    current.update(updates)
    tmp_path = CONFIG_FILE_PATH + ".tmp"
    try:
        with open(tmp_path, "w", encoding="utf-8") as f:
            json.dump(current, f, indent=2)
        os.replace(tmp_path, CONFIG_FILE_PATH)
        return True
    except OSError:
        try:
            os.remove(tmp_path)
        except OSError:
            pass
        return False


def load_language(name):
    """Reads language/<name>.lng - a plain UTF-8 KEY=Value text file, one
    entry per line, '#'-prefixed lines and blank lines ignored, and a
    literal two-character \\n inside a value unescaped into a real
    newline. Falls back to an empty dict if the file is missing or
    unreadable, so _()'s own fallback-to-key-itself behavior takes over
    rather than crashing the tool over a missing/corrupt translation file."""
    path = os.path.join(LANGUAGE_FOLDER, f"{name}.lng")
    result = {}
    try:
        with open(path, encoding="utf-8-sig") as f:
            for line in f:
                line = line.rstrip("\n").rstrip("\r")
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, _sep, value = line.partition("=")
                result[key.strip()] = value.replace("\\n", "\n")
    except (OSError, UnicodeDecodeError):
        return {}
    return result


_config = load_config()
_current_language = _config.get("language", DEFAULT_LANGUAGE)
_translations = load_language(_current_language)
if not _translations and _current_language != DEFAULT_LANGUAGE:
    _current_language = DEFAULT_LANGUAGE
    _translations = load_language(DEFAULT_LANGUAGE)


def _(key, **kwargs):
    """Looks up key in the currently loaded language file and applies any
    keyword substitutions. Falls back to the key itself, visibly
    un-translated, if missing - easier to notice and report than a
    silent KeyError."""
    text = _translations.get(key, key)
    if kwargs:
        try:
            return text.format(**kwargs)
        except (KeyError, IndexError):
            return text
    return text


# Log lines of the Qt Quick deck start with an upper-case word (PORT_SCAN, FLASH_FAILED ...);
# the word is looked up as QTLOG_<WORD> in the language file and shown in the chosen language.
# For these words the label is a whole sentence and the English detail that follows is dropped.
_LOG_LABEL_ONLY = frozenset({
    "FIRMWARE_SCAN_BLOCKED", "SWD_PROBE_SCAN_SKIPPED", "SWD_PROBE_SCAN_STARTED", "SWD_FLASH_BLOCKED",
    "SWD_OPTION_BYTE_CHECK_BLOCKED", "BOARD_SNAPSHOT_BLOCKED", "BOARD_SNAPSHOT_STARTED",
    "EXPANSION_TYPE_SAVE_BLOCKED", "MLX_VARIANT_SAVE_BLOCKED", "FREE_TOOL_SAVE_BLOCKED",
    "DEVICE_SERIAL_SAVE_BLOCKED", "ERROR", "BUS_MIXED_SPEEDS", "BUS_NO_HEAD_AT_ANY_SPEED", "BUS_ERRORS_SEEN", "BUS_LEGACY_HEAD",
    "BUS_RATES_DECLARED_DIFFER", "BUS_RATE_NOT_DECLARED",
})

# the log line (token) of each warning of urtc_can.bus_health
BUS_SYMPTOM_TOKENS = {
    "rates_declared_differ": "BUS_RATES_DECLARED_DIFFER",
    "mixed_bus_suspected": "BUS_MIXED_SPEEDS",
    "no_head_at_any_speed": "BUS_NO_HEAD_AT_ANY_SPEED",
    "bus_errors": "BUS_ERRORS_SEEN",
    "legacy_head_known": "BUS_LEGACY_HEAD",
}


def translate_log_line(message):
    """Shows a Qt Quick log line in the interface language. A line that does not start
    with a known word is returned unchanged."""
    token, _sep, rest = str(message).partition(" ")
    if token and token.replace("_", "").isalnum() and token.upper() == token:
        key = "QTLOG_" + token
        label = _translations.get(key)
        if label:
            if "{rate}" in label:
                return label.replace("{rate}", rest)      # the speed a head declares goes where the text puts it
            if rest and token not in _LOG_LABEL_ONLY:
                return f"{label}: {rest}"
            return label
    return str(message)

def translate_status(message):
    """Shows the status line of the window in the interface language. The status is a few uppercase English words (``CONNECTED COM3``): the
    longest run of words from the start that has a text (``QTSTATUS_<WORDS>``) is translated and what follows (the port, the bit rate) is kept.
    A status without a text is returned unchanged; a token such as ``SWD_FLASH_COMPLETE`` goes through ``translate_log_line``."""
    text = str(message)
    words = text.split(" ")
    for count in range(len(words), 0, -1):
        key = "QTSTATUS_" + re.sub(r"[^A-Z0-9]+", "_", " ".join(words[:count])).strip("_")
        label = _translations.get(key)
        if label:
            return " ".join([label, *words[count:]])
    return translate_log_line(text)


def _load_config_overrides(log=None):
    """Optional urtc_config.json next to firmware/ can override HMAC_KEY,
    SLAVE_HMAC_KEY, THIS_HARDWARE_ID, and the memory-map constants (slot
    sizes, flash page size, base addresses) without needing to edit or
    rebuild this script - useful for a different board revision, a
    rotated signing key, or (for the memory-map values) adapting this
    tool to a different chip variant or partition scheme down the line.
    Missing file is normal and silent for the memory-map/hardware-id
    fields (falls back to the compiled-in defaults above); a
    present-but-invalid file is logged and then also falls back to
    defaults for whichever fields it broke, rather than crashing the
    whole tool over a typo in a config file. hmac_key_hex/slave_hmac_key_hex
    are only needed for self-built images without a published signature -
    see _warn_if_insecure_keys below.

    Expected format (every key optional - only override what's actually
    changing):
        {
          "hardware_id": "0x0303CC01",
          "hmac_key_hex": "2526CC3E...",
          "slave_hmac_key_hex": "F6FC5EC3...",
          "app_max_size": 114688,
          "bootloader_max_size": 32768,
          "flash_page_size": 2048,
          "bootloader_flash_addr": "0x08000000",
          "app_flash_addr": "0x08008000",
          "frame_gap_ms": 1.0
        }
    """
    log = log or (lambda msg: None)

    def _warn_if_insecure_keys(overridden_fields):
        # Informational only: official images carry their own published
        # signature, so no key is the normal case. Without one, only a
        # self-built image (no .manifest.json) can't be flashed.
        missing = [f for f in ("hmac_key_hex", "slave_hmac_key_hex") if f not in overridden_fields]
        if missing:
            log(f"No {'/'.join(missing)} in {CONFIG_FILE_PATH} - images are flashed with the "
                f"signature published in their .manifest.json; a self-built image without one "
                f"needs that key (see urtc_config.json.example).")

    hw_id, key, slave_key = THIS_HARDWARE_ID, HMAC_KEY, SLAVE_HMAC_KEY
    app_max_size, bootloader_max_size = APP_MAX_SIZE, BOOTLOADER_MAX_SIZE
    flash_page_size = FLASH_PAGE_SIZE
    bootloader_addr, app_addr = BOOTLOADER_FLASH_ADDR, APP_FLASH_ADDR
    defaults = (hw_id, key, slave_key, app_max_size, bootloader_max_size, flash_page_size, bootloader_addr, app_addr, False)
    if not os.path.isfile(CONFIG_FILE_PATH):
        _warn_if_insecure_keys([])
        return defaults

    try:
        with open(CONFIG_FILE_PATH, "r", encoding="utf-8-sig") as f:
            cfg = json.load(f)
        if not isinstance(cfg, dict):
            raise ValueError("not a JSON object")
    except (OSError, ValueError) as e:
        # Nothing to salvage here - the file couldn't even be read as JSON
        # at all, so there's no per-field data to fall back on individually.
        log(f"WARNING: couldn't load {CONFIG_FILE_PATH} ({e}) - using compiled-in defaults instead.")
        _warn_if_insecure_keys([])
        return defaults

    # Each field is parsed independently below - a mistake in one (a typo
    # in a rarely-touched memory-map value, say) only reverts THAT field to
    # its compiled-in default and logs which one, rather than discarding
    # every other field that parsed correctly, including a HMAC key or
    # HardwareID the user got right.
    overridden = []
    skipped = []

    def _int_field(name, current):
        # Same string-or-number tolerance as hardware_id below - a
        # hand-edited JSON config is just as likely to have either.
        if name not in cfg:
            return current
        try:
            val = cfg[name]
            if isinstance(val, bool):
                # Python's bool is a subclass of int, so isinstance(val, str)
                # being False for a bool falls through to int(val) below,
                # which happily returns 1/0 for True/False with no error at
                # all - checked explicitly, ahead of that, so a JSON "true"
                # gets reported as skipped rather than silently becoming 1.
                raise TypeError(f"{name} must be a number or numeric string, not a boolean")
            if isinstance(val, float) and not val.is_integer():
                # int(114688.5) truncates to 114688 with no error at all -
                # same silent-precision-loss shape as the bool case above.
                # A float that happens to represent an exact integer
                # (114688.0) is fine to accept below; one with a real
                # fractional part almost certainly means a config mistake
                # for a memory address/size field, worth reporting rather
                # than quietly rounding down.
                raise TypeError(f"{name} has a fractional value ({val}), not a whole number")
            result = int(val, 0) if isinstance(val, str) else int(val)
            if not (0 <= result <= 0xFFFFFFFF):
                raise ValueError(f"{result} is out of range for a 32-bit value")
            overridden.append(name)
            return result
        except (ValueError, TypeError) as e:
            skipped.append(f"{name} ({e})")
            return current

    if "hardware_id" in cfg:
        try:
            val = cfg["hardware_id"]
            if isinstance(val, bool):
                raise TypeError("hardware_id must be a number or numeric string, not a boolean")
            # Accepts either a JSON string ("0x0303CC01" or a plain decimal
            # string) or a plain JSON number (50580689) - both are natural
            # ways to write this in a hand-edited config file, and int()'s
            # own two-argument form only accepts a string for the first
            # argument, raising TypeError on a bare JSON number otherwise.
            candidate_id = int(val, 0) if isinstance(val, str) else int(val)
            if not (0 <= candidate_id <= 0xFFFFFFFF):
                raise ValueError(f"{candidate_id} is out of range for a 32-bit HardwareID")
            hw_id = candidate_id
            overridden.append("hardware_id")
        except (ValueError, TypeError) as e:
            skipped.append(f"hardware_id ({e})")
    def _key_from_file(name):
        """The key of the file named by the setting `name` (64 hexadecimal digits). The text of the file is never put in a message."""
        value = cfg[name]
        if not isinstance(value, str) or not value.strip():
            raise ValueError("must be the path of a file")
        path = os.path.expandvars(os.path.expanduser(value.strip()))
        if not os.path.isabs(path):
            path = os.path.join(os.path.dirname(os.path.abspath(CONFIG_FILE_PATH)), path)
        try:
            with open(path, "r", encoding="utf-8-sig") as stream:
                text = stream.read().strip()
        except (OSError, UnicodeDecodeError) as error:
            raise ValueError(f"the file {path} cannot be read ({type(error).__name__})") from None
        if len(text) != 64 or any(c not in "0123456789abcdefABCDEF" for c in text):
            raise ValueError(f"the file {path} does not hold 64 hexadecimal digits")
        return bytes.fromhex(text)

    if "hmac_key_file" in cfg and "hmac_key_hex" not in cfg:
        try:
            key = _key_from_file("hmac_key_file")
            overridden.append("hmac_key_hex")
        except ValueError as e:
            skipped.append(f"hmac_key_file ({e})")
    if "slave_hmac_key_file" in cfg and "slave_hmac_key_hex" not in cfg:
        try:
            slave_key = _key_from_file("slave_hmac_key_file")
            overridden.append("slave_hmac_key_hex")
        except ValueError as e:
            skipped.append(f"slave_hmac_key_file ({e})")
    if "hmac_key_hex" in cfg:
        try:
            candidate_key = bytes.fromhex(cfg["hmac_key_hex"])
            if len(candidate_key) != 32:
                raise ValueError(f"must decode to 32 bytes, got {len(candidate_key)}")
            key = candidate_key
            overridden.append("hmac_key_hex")
        except (ValueError, TypeError) as e:
            skipped.append(f"hmac_key_hex ({e})")
    if "slave_hmac_key_hex" in cfg:
        try:
            candidate_slave_key = bytes.fromhex(cfg["slave_hmac_key_hex"])
            if len(candidate_slave_key) != 32:
                raise ValueError(f"must decode to 32 bytes, got {len(candidate_slave_key)}")
            slave_key = candidate_slave_key
            overridden.append("slave_hmac_key_hex")
        except (ValueError, TypeError) as e:
            skipped.append(f"slave_hmac_key_hex ({e})")
    app_max_size = _int_field("app_max_size", app_max_size)
    bootloader_max_size = _int_field("bootloader_max_size", bootloader_max_size)
    flash_page_size = _int_field("flash_page_size", flash_page_size)
    if flash_page_size != FLASH_PAGE_SIZE:
        # the bootloader's page is the HAL's fixed 2048 bytes: another size only desynchronises the page acknowledgements
        skipped.append(f"flash_page_size ({flash_page_size} is not the bootloader's {FLASH_PAGE_SIZE})")
        flash_page_size = FLASH_PAGE_SIZE
    bootloader_addr = _int_field("bootloader_flash_addr", bootloader_addr)
    app_addr = _int_field("app_flash_addr", app_addr)

    if overridden:
        log(f"Loaded config overrides from {CONFIG_FILE_PATH}: {', '.join(overridden)}")
    if skipped:
        log(f"WARNING: {CONFIG_FILE_PATH} had problems with: {'; '.join(skipped)} "
            f"- those specific fields fell back to their compiled-in defaults, "
            f"everything else above still applied.")
    _warn_if_insecure_keys(overridden)
    return (hw_id, key, slave_key, app_max_size, bootloader_max_size, flash_page_size,
            bootloader_addr, app_addr, bool(overridden))


# Applied at import time with no logger (silent) so every other module-level
# constant below sees the right values immediately; FlasherGUI.__init__ and
# run_cli() both re-run this WITH logging once a log sink actually exists,
# purely so the override (or its absence) is visible in the session log/CLI
# output - the values themselves don't change on the second call.
THIS_HARDWARE_ID, HMAC_KEY, SLAVE_HMAC_KEY, APP_MAX_SIZE, BOOTLOADER_MAX_SIZE, FLASH_PAGE_SIZE, \
    BOOTLOADER_FLASH_ADDR, APP_FLASH_ADDR, _CONFIG_LOADED = _load_config_overrides()

# "Production only" mode: when urtc_config.json has "require_production_signature": true, an
# image whose manifest says it is signed with the PUBLIC development key is refused. The
# official images in firmware/ are signed that way, so the default is off.
REQUIRE_PRODUCTION_SIGNATURE = _config.get("require_production_signature") is True

# Release signatures: a file with no `.sig` next to it is refused (a wrong one always is). "require_release_signature": false in urtc_config.json accepts the unsigned
# files, for images built on the bench. Only the exact value false switches it off; anything else keeps it on.
import flasher_release_signature as _release_signature  # noqa: E402


def release_signature_required(config: dict) -> bool:
    return config.get("require_release_signature") is not False


_release_signature.REQUIRE_RELEASE_SIGNATURE = release_signature_required(_config)

# Key check before the transfer: a bootloader that publishes the fingerprint of the signing key it accepts (the eight bytes of 0x7ED, sent right after its
# 0x7F9 answer; 0x7FA stays at the three bytes of the version) is compared with the fingerprint the image's manifest declares ("signing_key_id"). "warn" (the
# default) logs a mismatch and goes on, "refuse" stops before a single data frame is sent, "off" skips the comparison. A bootloader that does not send 0x7ED (an
# older one, or one without a key) or a manifest without the fingerprint is never a mismatch and never an error: there is nothing to compare.
KEY_ID_PRECHECK = str(_config.get("key_id_precheck", "warn")).strip().lower()
if KEY_ID_PRECHECK not in ("off", "warn", "refuse"):
    KEY_ID_PRECHECK = "warn"
BOOTLOADER_KEY_ID_BYTES = 8  # the whole payload of 0x7ED

# Signature check on this computer before the transfer: the record next to the image (`<image>.imgsig`) is verified against a pinned copy of the public trust table
# of the bootloaders (flasher_image_trust.py). "refuse" (the default) stops before a single frame is sent when the record does not verify, "warn" logs it and goes
# on, "off" skips the check. The bootloader always decides; if the pinned table of this tool is behind and says "unknown key" for a good image, use "warn".
def imgsig_precheck_mode(config: dict) -> str:
    mode = str(config.get("imgsig_precheck", "refuse")).strip().lower()
    return mode if mode in ("off", "warn", "refuse") else "refuse"


IMGSIG_PRECHECK = imgsig_precheck_mode(_config)

# The header inside the image: an image built with the header slot sealed (docs/IMAGE_HEADER.md of URTC-COMMON) states the hardware it is for, its version, its length and
# its CRC-32 inside the file. "image_header_policy" decides what happens to an image WITHOUT that header: "accept" (flash it), "warn" (the default: flash it and say that its
# identity could not be checked) or "require" (refuse it before a single frame is sent). A header that is there is always checked and a bad one is always refused; a value
# that is not one of the three words means "require".
from urtc_can import image_header as _image_header  # noqa: E402

IMAGE_HEADER_POLICY = _image_header.parse_policy(_config.get("image_header_policy"))

# Pacing between the 8-byte data frames of a transfer: "frame_gap_ms" in urtc_config.json (a number of milliseconds, default 1.0). 0 sends the frames back to back
# (the adapter's own queue then sets the pace), the ceiling of 50 ms keeps a typo from turning a 112 KB image into a quarter-hour wait. Anything that is not a
# number inside the limits (text, a boolean, NaN, a negative or too large value) falls back to the default and is reported once by frame_gap_problem().
FRAME_GAP_MS_DEFAULT = 1.0
FRAME_GAP_MS_MIN = 0.0
FRAME_GAP_MS_MAX = 50.0


def parse_frame_gap_ms(value):
    """Return (gap in milliseconds, problem or None) for a raw configuration value; a missing value (None) is the default and not a problem."""
    if value is None:
        return FRAME_GAP_MS_DEFAULT, None
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return FRAME_GAP_MS_DEFAULT, f"frame_gap_ms must be a number of milliseconds, not {value!r}"
    try:
        gap = float(value)
    except OverflowError:   # JSON allows a whole number of any size
        return FRAME_GAP_MS_DEFAULT, f"frame_gap_ms is outside {FRAME_GAP_MS_MIN:g}-{FRAME_GAP_MS_MAX:g} ms"
    if gap != gap or not (FRAME_GAP_MS_MIN <= gap <= FRAME_GAP_MS_MAX):
        return FRAME_GAP_MS_DEFAULT, f"frame_gap_ms {value!r} is outside {FRAME_GAP_MS_MIN:g}-{FRAME_GAP_MS_MAX:g} ms"
    return gap, None


FRAME_GAP_MS, FRAME_GAP_PROBLEM = parse_frame_gap_ms(_config.get("frame_gap_ms"))
FRAME_GAP_S = FRAME_GAP_MS / 1000.0

# The banner image is a bundled asset, not a user-supplied file - a
# genuinely different location than FIRMWARE_FOLDER above when frozen.
# PyInstaller's --onefile mode extracts files added via --add-data to a
# temporary directory at sys._MEIPASS, separate from wherever the .exe
# itself sits (that's base_dir, used above for firmware/ specifically
# because it's meant to be user-editable without a rebuild).
if getattr(sys, "frozen", False):
    _assets_base = getattr(sys, "_MEIPASS", base_dir)
else:
    _assets_base = os.path.dirname(os.path.abspath(__file__))
ICON_IMAGE_PATH = os.path.normpath(os.path.join(_assets_base, "assets", "urtc_icon.png"))


# Same 25 tool profiles as tester_config.py's own TOOL_NAMES - kept as a
# separate copy rather than a shared import between the two tools' own
# config modules (they're intentionally independent projects, not a
# shared package), used here only for the free tool configuration
# picker (0x1A2) in the CAN OTA tab.
TOOL_NAMES = {
    0: "Soldering Iron", 1: "Paste Dispenser", 2: "Liquid Dispenser",
    3: "Screwdriver", 4: "Vacuum Pickup", 5: "Drill",
    6: "Gripper (Gimbal)", 7: "Gripper (NEMA)", 8: "AOI Inspection",
    9: "Laser Engraver", 10: "3D Printer", 11: "Scan Probe",
    12: "SMT Pick & Place", 13: "Electromagnet", 14: "Spot Welder",
    15: "Conformal Coating", 16: "Vacuum Gripper (LG)", 17: "Flying Probe",
    18: "UV Curing", 19: "Hot Air Rework", 20: "Press-Fit Inserter",
    21: "Crimping Actuator", 22: "Thermal Inspection", 23: "Paste Jetting",
    24: "Ultrasonic Welder",
}
