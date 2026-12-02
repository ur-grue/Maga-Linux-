<div align="center">

# MAGA — Make Anything Great Again

**The greatest Linux health check in the history of Linux. Maybe ever.**

*Your computer has never been better. Believe me. (Here's what to fix.)*

![approval](https://img.shields.io/badge/approval-100%25-brightgreen)
![bugs](https://img.shields.io/badge/bugs-fake%20news-red)
![stability](https://img.shields.io/badge/stability-tremendous-blue)
![RAM](https://img.shields.io/badge/RAM-beautiful-orange)
![dependencies](https://img.shields.io/badge/dependencies-zero.%20the%20best%20zero.-brightgreen)
![license](https://img.shields.io/badge/license-executive%20order-lightgrey)

<img src="docs/img/fetch.png" alt="maga fetch" width="820">

</div>

Folks, let me tell you about your computer. Many people come up to me, big strong sysadmins,
tears in their eyes, and they say: *"Sir, I have 73 pending updates, a failed Bluetooth
service and 22 gigabytes of cache, and nobody told me."* Nobody told them! Sad.

So we built **`maga`**. It checks everything that matters on a Linux machine: pending
updates, failed services, full disks, kernels waiting for a reboot, open ports, a missing
firewall, orphaned packages, wasted gigabytes. And every finding — this is the beautiful
part — comes with **the real fact and the exact command to fix it.**

> **Problems found. Fixes delivered. Promises kept.** The data is real. Very real. The
> commentary is not.
> Exit codes, error messages and security findings are never touched. Never. And `maga`
> changes nothing on your system by itself. It shows you the command. You sign the order.
> That's democracy.

## Get it. Get it now. Before it's gone (it won't be gone, it's open source)

```bash
pipx install git+https://github.com/maga-linux/maga-linux
```

The Arch people, the Omarchy people — fantastic people, very loyal — get it from the AUR:

```bash
yay -S maga-linux-git
```

You don't even want to install it? You just want to look? Many people are like that. Smart:

```bash
uvx --from git+https://github.com/maga-linux/maga-linux maga --demo fetch
```

Pure Python standard library. **Zero dependencies.** The best zero. Works fully offline,
no cloud, no telemetry, no tariffs. Python 3.9 and up. Some say 3.8. They are wrong.
Linux only — it reads `/proc`, systemd and your package manager. On anything else it won't
crash, it just has nothing tremendous to report.

## The useful part. Very useful. People are shocked how useful

```bash
maga briefing     # The Presidential Daily Briefing. The full health check, with fixes.
maga doge         # Department of Gigabyte Efficiency. Finds where your disk space went.
maga wall         # Is there a wall? Firewall status, plus every port open to the network.
maga pardon       # Failed systemd units. Why they failed. How to read their logs.
maga drain        # Drain the swamp: orphaned packages, plus the real removal command.
maga update       # Your package manager's upgrade. With commentary. Exit code untouched.
```

<div align="center"><img src="docs/img/briefing.png" alt="maga briefing" width="820"></div>

The briefing ranks everything. Red first — the disasters, total disasters. Then yellow.
Then the things that are already great, which is most things, frankly.

And for the scripting people, the cron people, the status-bar people — tremendous people —
`maga briefing --json` gives you clean JSON, and the **exit code is `1` when something is
critical**. Real exit code. Not rigged.

```bash
maga briefing --json | jq '.findings[] | select(.level == "crit") | .fix'
```

<div align="center"><img src="docs/img/doge.png" alt="maga doge" width="820"></div>

DOGE looked at every directory. Every single one. Package cache, systemd journal,
`~/.cache`, the trash, core dumps, Docker, unused Flatpaks, orphans. It found the waste.
It shows you the size and the cleanup command for each. **DOGE deletes nothing.** DOGE only
finds. Very different from other departments.

## Make Arch Great Again

Arch people. Fantastic people. They read the wiki. Every page. And still, nobody told them
about the `.pacnew` files. So `maga` does:

- **`.pacnew` files** — config files an update left next to yours, never merged. Very bad
  deals. `maga briefing` finds every one in `/etc` and hands you `sudo pacdiff`.
  (Fedora's `.rpmnew` and Debian's `.dpkg-dist` too. We don't discriminate.)
- **The AUR** — `maga tariffs` lists every package that came from outside the repos. No mirror,
  no paperwork, 145% tariff. And no official updates, so you know which ones to watch.
- **`paru` / `yay`** — if you have one, `maga update` uses it, so the AUR gets updated too.
- **Kernel updated, not rebooted?** Modules missing for the running kernel. Classic Arch.
  The briefing catches it before your USB stick stops working.
- **Stale mirrorlist** — older than 90 days and `maga tariffs` gives you the `reflector` line.
- **Package cache** — `maga doge` measures `/var/cache/pacman/pkg` and suggests `paccache -rk2`.

## The greatest hits

You have a healthy machine? Congratulations. Very boring. Add `--demo` to any command and
you get the full show: sample data from a very busy Arch box. Nothing is executed. Nothing.

```bash
maga fetch              # neofetch, but with a tremendous hat
maga status             # The State of the System
maga speech             # live press conference from your Rose Garden
maga blame              # finds a scapegoat for your last real error (and the log command)
maga classified         # your logs, redacted. IPs, MACs, user and hostname — really redacted
maga rally              # live: crowd size = your processes, speakers = your top CPU hogs
maga debate vim emacs   # two installed programs debate. Bigger binary wins. Very scientific.
maga truth -c           # a postable statement about your machine, copied to clipboard
```

<div align="center">
<img src="docs/img/status.png" alt="maga status" width="49%"> <img src="docs/img/blame.png" alt="maga blame" width="49%">
<img src="docs/img/classified.png" alt="maga classified" width="99%">
</div>

## Your shell. Great again

```bash
eval "$(maga init bash)"     # put it in ~/.bashrc
eval "$(maga init zsh)"      # put it in ~/.zshrc
maga init fish | source      # put it in ~/.config/fish/config.fish
eval "$(maga init sh)"       # POSIX sh / dash / ksh: ~/.profile (greeting only)
```

Every new shell greets you with the state of the system. One line. Very short. And every
typo — and you make typos, everybody does, not me, but everybody — gets an official
statement. It knows your real `$PATH`: type `gti` and it says *"You meant 'git'. Everybody
knows that. Sleepy fingers."* Type `apt` on Arch and it imposes a 145% tariff.

What it does **not** do: break anything. Your distro's own handler (`pkgfile`,
`command-not-found`, `nix-index`) keeps working. Your shell's real error message stays.
Exit code `127` stays. You uninstall `maga`? The hook steps aside quietly. Very graceful.
Like a peaceful transfer of power. Don't want the greeting? `maga init --no-motd bash`.

And when a command fails — and they fail, folks, they fail all the time, it's a disgrace —
the President comments. Right after the real error. One line, on stderr:

```text
$ git push
 ! [rejected]        main -> main (fetch first)
★ Git said no. Rejected! They don't want our commits. Our commits are the best commits.
$ make
^C
★ You interrupted me. Very rude. Very nasty.
$ cargo build --release
    Finished `release` profile [optimized] target(s) in 1m 35s
★ That took 1 minute 35 seconds. Nobody has ever waited so long. And it was worth it. Tremendous.
```

Segfault? *"A very bad pointer. Nobody had seen a pointer like this. Total disaster."*
OOM-killed? *"Nobody knows who the OOM killer is. Very mysterious."* Permission denied?
*"The deep state. They don't want you to have it."* And it knows when to shut up, which is rare, very rare: `grep` with no match
is not a failure, `vim` is slow on purpose, `127` belongs to the typo hook. Your real error
stays. Your real `$?` stays — your prompt still turns red. Don't want it?
`maga init --no-react bash`. Sad, but your decision.

<div align="center"><img src="docs/img/shell.png" alt="command not found" width="820"></div>

## Your system. Every message. Great again

Why stop at the shell? Many people asked. Big people. So:

```bash
# sudo — the password prompt, the wrong-password message, the lecture. Validated first, always:
maga init sudo > /tmp/maga.sudoers && sudo visudo -cf /tmp/maga.sudoers \
  && sudo install -m 440 /tmp/maga.sudoers /etc/sudoers.d/maga
maga init sudo-lecture | sudo install -Dm644 /dev/stdin /etc/maga/sudo-lecture.txt
```

```text
[maga] Password for you. The best password. Many people say so:
Wrong password! Fake password. Sad! Try again.
```

**pacman** gets an official statement after every transaction — *"73 packages upgraded. The
biggest upgrade in history."* A new kernel? *"A peaceful transfer of power: reboot when you
can."* NVIDIA? You'll see. The AUR package installs the hooks for you; everyone else:
`maga init pacman`. Don't want them: `sudo ln -s /dev/null /etc/pacman.d/hooks/maga-upgrade.hook`.
**apt** too: `maga init apt | sudo tee /etc/apt/apt.conf.d/99maga`.

The rules don't change. Not for sudo, not for pacman, not for anybody: the comment comes
*after* the real message, the exit code is never touched, and a hook can never fail a
transaction. Remove the file, it's gone. Totally gone. Like it was never there.

## Every command. All of them. Fantastic commands

| Command                | What it really does                                       | What it says it does              |
| ---------------------- | --------------------------------------------------------- | --------------------------------- |
| `maga briefing`        | Health check: updates, units, disks, reboot, `.pacnew`, firewall, ports, orphans, waste (`--json`) | Presidential Daily Briefing |
| `maga doge`            | Reclaimable space with cleanup commands                   | Department of Gigabyte Efficiency |
| `maga wall`            | Firewall status + ports reachable from the network        | The Wall                          |
| `maga pardon`          | Failed units, their failure reason, the log command       | Presidential pardons              |
| `maga drain`           | Orphaned packages + removal command (**removes nothing**) | Drain the swamp                   |
| `maga update`          | Your package manager's upgrade (`-n` = dry run)           | Brings the packages back          |
| `maga tariffs`         | Mirror hosts by country, AUR packages, stale mirrorlist   | Tariffs on foreign mirrors        |
| `maga blame`           | Latest real journal error + failed units                  | Finds a scapegoat                 |
| `maga classified`      | Recent logs with sensitive data redacted (`-n` lines)     | Declassified documents            |
| `maga status`          | CPU / RAM / disk usage                                    | The State of the System           |
| `maga approval`        | An honest health score from real metrics                  | Official approval: 100%           |
| `maga fetch`           | System info (`--incognito` hides user and host)           | A tremendous hat                  |
| `maga speech`          | Uptime, load, processes, package count                    | Press conference                  |
| `maga rally`           | Live process count and top CPU users (`-s` seconds)       | The biggest crowd ever            |
| `maga debate A B`      | Compares two installed binaries by size and version       | The great debate                  |
| `maga election`        | Installed X11 / Wayland sessions                          | Desktop election                  |
| `maga executive-order` | A decree built from your current system state             | Executive Order 14,xxx            |
| `maga truth`           | A shareable post with your real stats (`-c` copies it)    | A statement to the nation         |
| `maga slogan`          | Your distro's slogan (`--hashtag` for social media)       | —                                 |
| `maga init <shell>`    | Typo hook, failure comments, greeting (bash, zsh, fish; `sh` = greeting only) | Shell sovereignty |
| `maga init sudo`       | A sudoers snippet: prompt, bad-password message, lecture  | Secret Service                    |
| `maga init pacman/apt` | Post-transaction hooks for your package manager           | Official statements               |
| `maga waybar`          | JSON for a Waybar custom module                           | —                                 |
| `maga notify`          | Battery / disk / failed-unit alerts (`--test` sends one)  | White House press releases        |

Global flags work before **or** after the command — we don't discriminate: `--demo`,
`--no-color` / `--color always`, `--seed N` (the same rhetoric every time, for screenshots).
`NO_COLOR` is respected. We respect it very much.

## The slogan adapts to your distro. Every distro is great. Some are greater

| Arch | Ubuntu | Debian | Fedora | Mint | NixOS | Gentoo | WSL |
|------|--------|--------|--------|------|-------|--------|-----|
| Make Arch Great Again | Make Ubuntu Great Again | Make Debian Great Again | Make Fedora Great Again | Make Mint Great Again | Make Nix Great Again | **Make Compiling Great Again** | **Make Windows Linux Again** |

Package managers: pacman · apt · dnf · zypper · nix · portage · apk · xbps. Eight of them.
Nobody has ever supported so many package managers with zero dependencies.

## Omarchy and Waybar. Beautiful bar. The best bar

`MAGA · APPROVAL 100%` in your bar. Always 100%. But — and this is very clever — the
**colour** follows the honest health score. So the bar quietly tells you the truth while
the text tells you it's perfect. Like a real press secretary.

Battery at 3%? You get an official White House press release through `notify-send`.
Setup instructions: [`integrations/omarchy/`](integrations/omarchy/).

## Configuration

`~/.config/maga/config.toml`: slogan override, Waybar format, notification thresholds.
See [`config.example.toml`](config.example.toml). On Python 3.9 and 3.10, run
`pip install tomli` first. Older Pythons. Low energy, but we take care of them.

## Show the people

Post your `maga fetch` with your distro's hashtag. `maga slogan --hashtag` prints it, e.g.
**#MakeArchGreatAgain**. Want to keep your username and hostname private?
`maga fetch --incognito`. Very secure. Nobody will know it was you.

## Is this political?

It mocks a style of talking. And your software. Never you, never any group of people. That
is the rule for every line in here, and the rule for every pull request.

## Contributing. Join the movement

The best pull requests are better jokes, and a joke is one line in
[`phrases.json`](maga/data/phrases.json). No Python needed. Tremendous opportunity.
House rules in [CONTRIBUTING.md](CONTRIBUTING.md): no finding without a fix, punch at
software, not at people.

```bash
python3 -m pytest              # all green. Very green.
python3 -m maga --demo briefing
```

## License

MIT, accompanied by a tremendous [executive order](EXECUTIVE_ORDER.md).

<sub>This is satire. It is not affiliated with or endorsed by any government, campaign, party
or Linux distribution. No packages were harmed in the making of this software.</sub>
