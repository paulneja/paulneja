#!/usr/bin/env python3
import sys

BASE = sys.argv[1] if len(sys.argv) > 1 else "https://raw.githubusercontent.com/paulneja/paulneja/output"
GH = "https://github.com/paulneja"


def pic(name, w, alt):
    return (f'<picture><source media="(prefers-color-scheme: dark)" srcset="{BASE}/{name}-dark.svg">'
            f'<img src="{BASE}/{name}-light.svg" width="{w}" align="top" alt="{alt}"></picture>')


def link(repo, inner):
    return f'<a href="{GH}/{repo}">{inner}</a>'


cards = ["linux-esp32s3", "Zevory-Linux", "Syscage", "Quorvi-Launcher", "vitrilyr", "Archdroid"]
rows = []
for i in range(0, len(cards), 2):
    rows.append("".join(link(c, pic(f"card-{c.lower()}", 418, c)) for c in cards[i:i + 2]))

print(f'''<p align="center">{pic("hero-text", 396, "paulneja. Kernels, boot chains and software for machines too small to run them.")}{pic("hero-scene", 440, "An ESP32-S3 board turning slowly while the layers of its Linux stack float above it as glass: firmware and Linux on its two cores, the kernel, userland and a login prompt.")}</p>

<p align="center">{link("Linux-on-esp32-S3", pic("featured", 836, "Linux on the ESP32-S3. Real Linux on the chip, not emulated, with WiFi, SSH, Bash and fork()."))}</p>

<p align="center">{rows[0]}</p>
<p align="center">{rows[1]}</p>
<p align="center">{rows[2]}</p>

<details name="more"><summary>{pic("open-boot", 836, "Boot the board")}</summary>

<p align="center">{pic("console", 836, "The real serial console of the board: boot, login, uname, free, a fork from Bash, MicroPython and ping.")}</p>
</details>
<details name="more"><summary>{pic("open-fork", 836, "fork() without an MMU")}</summary>

<p align="center">{pic("fork", 836, "Parent and child share one address range. On every context switch the cache MMU entries are exchanged to point at the other process memory bank.")}</p>
</details>

<p align="center">{pic("year", 836, "Contributions over the last twelve months, one bar per week.")}</p>

<p align="center">
  <a href="mailto:paulnejacontacto@gmail.com">Email</a>&nbsp;&nbsp;&nbsp;
  <a href="https://paulnejaweb.duckdns.org/">Website</a>&nbsp;&nbsp;&nbsp;
  <a href="https://x.com/Paulnejadev">X</a>
</p>''')
