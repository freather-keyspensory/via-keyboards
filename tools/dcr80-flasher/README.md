# DCR80 VIA Flasher

Windows: double-click DCR80-VIA-Flasher.exe. Python is not required.
The DCR80 VIA firmware is bundled inside the executable.
Connect a DCR80 in RP2 bootloader mode. Each successful firmware copy adds
one to the session counter and plays a sound. Flashing occurs once per
connection. Press Ctrl+C in the console to stop. The counter resets on restart.
A successful copy confirms transfer, not post-flash device functionality.

Source: flash_dcr80.py also runs with Python 3 on Windows and macOS.
