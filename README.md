<div align="center">

# MAGA — Make Anything Great Again

**A politically unstable frontend for a perfectly stable operating system.**

*Your computer has never been better. Believe me.*

![approval](https://img.shields.io/badge/approval-100%25-brightgreen)
![bugs](https://img.shields.io/badge/bugs-fake%20news-red)
![stability](https://img.shields.io/badge/stability-tremendous-blue)
![RAM](https://img.shields.io/badge/RAM-beautiful-orange)
![dependencies](https://img.shields.io/badge/dependencies-zero.%20the%20best%20zero.-brightgreen)
![license](https://img.shields.io/badge/license-executive%20order-lightgrey)

<img src="docs/img/fetch.png" alt="maga fetch" width="820">

</div>

`maga` reads **real** system data — CPU, RAM, disk, journal, failed units, mirrors,
orphaned packages, firewall — and interprets it politically. Absurdly so.

> **The data is real. The interpretation is absurd.**
> Exit codes, error messages and security findings are never altered. Only the commentary is.

## Install

```bash
pipx install git+https://github.com/maga-linux/maga-linux
```

Arch / Omarchy (AUR):

```bash
yay -S maga-linux-git
```

Or just try it, no install:

```bash
git clone https://github.com/maga-linux/maga-linux && cd maga-linux && python3 -m maga fetch
```

Pure Python standard library. Zero dependencies. Fully offline. No AI, no telemetry, no tariffs.

## The greatest hits

```bash
maga fetch        # neofetch, but with a tremendous hat
maga status       # The State of the System
maga speech       # live press conference from your Rose Garden
maga blame        # finds a scapegoat for your last real error
maga classified   # your logs, redacted (IPs, MACs, user & hostname really are)
maga truth -c     # a postable statement about your machine, copied to clipboard
```

<div align="center">
<img src="docs/img/status.png" alt="maga status" width="49%"> <img src="docs/img/blame.png" alt="maga blame" width="49%">
<img src="docs/img/classified.png" alt="maga classified" width="99%">
</div>

## Your shell, but great again

```bash
eval "$(maga init bash)"     # ~/.bashrc
eval "$(maga init zsh)"      # ~/.zshrc
maga init fish | source      # ~/.config/fish/config.fish
```

You get a one-line greeting on every new shell, and every typo gets an official statement.
Existing handlers (`pkgfile`, `command-not-found`, `nix-index`) keep working, and the real
error message and exit code `127` stay exactly as they were.

<div align="center"><img src="docs/img/shell.png" alt="command not found" width="820"></div>

## Every command

| Command                | What it really does                                    | What it says it does                     |
| ---------------------- | ------------------------------------------------------ | ---------------------------------------- |
| `maga fetch`           | System info (`--incognito` hides user/host)            | A tremendous hat                         |
| `maga status`          | CPU / RAM / disk usage                                 | The State of the System                  |
| `maga update`          | Runs your package manager's upgrade (`-n` = dry run)   | Brings the packages back                 |
| `maga speech`          | Uptime, load, processes, package count                 | Press conference                         |
| `maga blame`           | Latest journal error + failed units                    | Finds a scapegoat                        |
| `maga tariffs`         | Your mirror / repository hosts by country              | Tariffs on foreign mirrors               |
| `maga deport`          | Lists orphaned packages — **removes nothing**          | Border patrol                            |
| `maga wall`            | ufw / firewalld / nftables / iptables status           | The Wall                                 |
| `maga pardon`          | `systemctl --failed`                                   | Presidential pardons                     |
| `maga approval`        | An honest health score from real metrics               | Official approval: 100%                  |
| `maga election`        | Installed X11/Wayland sessions                         | Desktop election, certified by incumbent |
| `maga classified`      | Recent logs with sensitive data redacted               | Declassified documents                   |
| `maga executive-order` | A decree built from your current system state          | Executive Order 14,xxx                   |
| `maga truth`           | A shareable post with your real stats (`-c` copies)    | A statement to the nation                |
| `maga init <shell>`    | command-not-found hook + greeting                      | Shell sovereignty                        |
| `maga waybar`          | JSON for a Waybar custom module                        | —                                        |
| `maga notify`          | Battery / disk / failed-unit alerts via `notify-send`  | White House press releases               |

Global flags: `--no-color`, `--seed N` (reproducible rhetoric), `--demo` (sample data from a busy Arch box).

## The slogan adapts to your distro

| Arch | Ubuntu | Debian | Fedora | Mint | NixOS | Gentoo | WSL |
|------|--------|--------|--------|------|-------|--------|-----|
| Make Arch Great Again | Make Ubuntu Great Again | Make Debian Great Again | Make Fedora Great Again | Make Mint Great Again | Make Nix Great Again | **Make Compiling Great Again** | **Make Windows Linux Again** |

Package managers: pacman · apt · dnf · zypper · nix · portage.

## Omarchy / Waybar

`MAGA · APPROVAL 100%` in your bar, always. Its **colour** follows the honest health score,
so the bar quietly tells you the truth. Battery at 3%? You'll get an official White House
press release. Setup: [`integrations/omarchy/`](integrations/omarchy/).

## Share your screenshot

Post your `maga fetch` with your distro's hashtag (`maga slogan` prints it), e.g.
**#MakeArchGreatAgain**. Use `maga fetch --incognito` if you'd rather not show user and hostname.

## Contributing

The best PRs are better jokes, and they're just one line in
[`phrases.json`](maga/data/phrases.json). See [CONTRIBUTING.md](CONTRIBUTING.md).
House rule: punch at software, not at people.

## License

MIT, accompanied by a tremendous [executive order](EXECUTIVE_ORDER.md).

<sub>This is satire. It is not affiliated with or endorsed by any government, campaign, party or Linux distribution.
No packages were deported in the making of this software.</sub>
