#!/usr/bin/env python3
"""Watch for an RP2040 bootloader drive and flash dcr80_via.uf2.

Keep this script beside the firmware. Run with Python 3 on Windows or macOS.
Press Ctrl+C to stop. The flash counter applies to the current run.
"""

import ctypes
import os
from pathlib import Path
import platform
import shutil
import struct
import subprocess
import time


FIRMWARE = Path(__file__).resolve().with_name("dcr80_via.uf2")
POLL_SECONDS = 0.5


def rp2_drives():
    if platform.system() == "Windows":
        mask = ctypes.windll.kernel32.GetLogicalDrives()
        roots = [Path(f"{chr(65 + i)}:/") for i in range(26) if mask & (1 << i)]
    elif platform.system() == "Darwin":
        roots = list(Path("/Volumes").iterdir())
    else:
        raise RuntimeError("This script supports Windows and macOS.")

    found = set()
    for root in roots:
        try:
            info = (root / "INFO_UF2.TXT").read_text(errors="replace")
            if "Board-ID: RPI-RP2" in info:
                found.add(root)
        except OSError:
            pass
    return found


def validate_firmware():
    data = FIRMWARE.read_bytes()
    if not data or len(data) % 512:
        raise ValueError("Firmware is not a valid UF2 file.")
    for offset in range(0, len(data), 512):
        block = data[offset:offset + 512]
        if (struct.unpack_from("<II", block) != (0x0A324655, 0x9E5D5157)
                or struct.unpack_from("<I", block, 508)[0] != 0x0AB16F30
                or not struct.unpack_from("<I", block, 8)[0] & 0x2000
                or struct.unpack_from("<I", block, 28)[0] != 0xE48BFF56):
            raise ValueError("Firmware is not an RP2040 UF2 file.")


def beep():
    try:
        if platform.system() == "Windows":
            import winsound
            winsound.MessageBeep(winsound.MB_OK)
        else:
            subprocess.Popen(
                ["/usr/bin/afplay", "/System/Library/Sounds/Glass.aiff"],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
    except OSError:
        print("\a", end="", flush=True)


def main():
    count = 0
    # Remember attempted drives until they disconnect, including failed copies.
    # This prevents a partially failed flash from being retried repeatedly.
    attempted = set()
    print("DCR80 VIA automatic flasher — Ctrl+C to quit", flush=True)
    print(f"Firmware: {FIRMWARE}", flush=True)
    print("Waiting for an RP2 bootloader drive…", flush=True)
    try:
        while True:
            try:
                validate_firmware()
                connected = rp2_drives()
                attempted.intersection_update(connected)
                for drive in sorted(connected - attempted):
                    attempted.add(drive)
                    print(f"RP2 detected at {drive}. Flashing…", flush=True)
                    try:
                        # Closing the complete copy triggers the RP2 reboot.
                        shutil.copyfile(FIRMWARE, drive / FIRMWARE.name)
                    except OSError as error:
                        print(f"Flash failed: {error}. Reconnect RP2 to retry.", flush=True)
                    else:
                        count += 1
                        print(f"Flash successful. Counter: {count}", flush=True)
                        beep()
            except (OSError, ValueError, RuntimeError) as error:
                # Stay running so a missing/replaced firmware can be corrected.
                message = str(error)
                if message != getattr(main, "last_error", None):
                    print(f"Waiting: {message}", flush=True)
                main.last_error = message
            time.sleep(POLL_SECONDS)
    except KeyboardInterrupt:
        print(f"\nStopped. Successful flashes: {count}", flush=True)


if __name__ == "__main__":
    main()
