# MAGA — Make Anything Great Again

*Your computer has never been better. Believe me.*

**A politically unstable frontend for a perfectly stable operating system.**

![approval](https://img.shields.io/badge/approval-100%25-brightgreen)
![bugs](https://img.shields.io/badge/bugs-fake%20news-red)
![stability](https://img.shields.io/badge/stability-tremendous-blue)
![RAM](https://img.shields.io/badge/RAM-beautiful-orange)
![license](https://img.shields.io/badge/license-executive%20order-lightgrey)

`maga` is a cross-distribution satire layer for Linux. It reads **real** system data —
CPU, memory, disk, journal, failed units, package sources, orphans, firewall — and
interprets it politically. Absurdly so.

> **Design principle:** The system data is real. Its interpretation is absurd.
> Exit codes, error messages, security findings and package-manager behaviour are never altered.

## Install

Pure Python standard library, no dependencies, fully offline. No LLM, no network calls.

```bash
pipx install git+https://github.com/<you>/maga-linux
```

or from a checkout:

```bash
pip install --user .
```

or without installing:

```bash
python3 -m maga status
```

## The slogan adapts to your distribution

Detected from `/etc/os-release`:

| Distribution  | Slogan                     |
| ------------- | -------------------------- |
| Arch          | Make Arch Great Again      |
| Ubuntu        | Make Ubuntu Great Again    |
| Debian        | Make Debian Great Again    |
| Fedora        | Make Fedora Great Again    |
| Mint          | Make Mint Great Again      |
| NixOS         | Make Nix Great Again       |
| Gentoo        | Make Compiling Great Again |
| Windows (WSL) | Make Windows Linux Again   |
| anything else | Make *Name* Great Again    |

## Commands

| Command                | What it really does                              | What it says it does                        |
| ---------------------- | ------------------------------------------------ | ------------------------------------------- |
| `maga status`          | CPU / RAM / disk usage                           | The State of the System                     |
| `maga update`          | Runs your package manager's upgrade (`-n` = dry) | Brings the packages back                    |
| `maga speech`          | Uptime, load, processes, package count           | Press conference in the Rose Garden         |
| `maga blame`           | Latest journal error + failed units              | Finds a scapegoat                           |
| `maga tariffs`         | Lists repository / mirror hosts by TLD           | Imposes tariffs on foreign mirrors          |
| `maga deport`          | Lists orphaned packages (**removes nothing**)    | Border patrol                               |
| `maga wall`            | ufw / firewalld / nftables / iptables status     | The Wall                                    |
| `maga pardon`          | `systemctl --failed`                             | Presidential pardons                        |
| `maga approval`        | Honest health score from real metrics            | Official approval: 100%                     |
| `maga election`        | Installed X11/Wayland sessions                   | Desktop election, certified by the incumbent|
| `maga classified`      | Recent journal/dmesg lines, IPs/host/user redacted | Declassified documents                    |
| `maga executive-order` | Decree built from the current system state       | Executive Order 14,xxx                      |
| `maga waybar`          | JSON for a Waybar custom module                  | —                                           |
| `maga notify`          | Battery / disk / failed-unit alerts via `notify-send` | Press releases                         |

Global flags: `--no-color`, `--color always`, `--seed N` (reproducible rhetoric for screenshots).

```
$ maga status

  ★ ★ ★  MAKE ARCH GREAT AGAIN  ★ ★ ★
         THE STATE OF THE SYSTEM

  CPU         12%  █░░░░░░░░░░░  TREMENDOUS
  Memory      94%  ███████████░  RECORD-BREAKING
  Disk        78%  █████████░░░  BEAUTIFUL
  Approval   100%  ████████████  HISTORIC

  “We have the best memory. We're using almost all of it. Other
  distributions waste their RAM by not using it.”
      — Office of the President of Arch Linux
```

## Supported package managers

pacman · apt · dnf · zypper · nix · portage. `maga update` uses `sudo`/`doas`/`run0`
when not root, passes your terminal straight through, and **returns the package
manager's real exit code**.

## Omarchy integration

A Waybar module (`MAGA · APPROVAL 100%`, coloured by the honest score) and a systemd
user timer for White House press releases. See [`integrations/omarchy/`](integrations/omarchy/).

## Configuration

`~/.config/maga/config.toml` — see [`config.example.toml`](config.example.toml).
All rhetoric lives in [`maga/data/phrases.json`](maga/data/phrases.json); pull requests
with better phrases are welcome. Very welcome. The best pull requests.

## Development

```bash
python3 -m pytest
```

## License

MIT, accompanied by a tremendous [executive order](EXECUTIVE_ORDER.md).

This is political satire. It is not affiliated with, endorsed by, or in any way
approved by any government, campaign, or distribution.
