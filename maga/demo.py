"""Demo mode: sample data from a typical, heavily loaded Arch box.

Used for README screenshots and `--demo`. Everything else in maga uses real data.
"""

from __future__ import annotations

from . import distro, pkg, sysinfo


class _DemoPacman(pkg.Pacman):
    def available(self):
        return True

    def update_cmds(self):
        return [["sudo", "pacman", "-Syu"]]

    def orphans(self):
        return ["python-pip-legacy", "electron25", "gnome-weather", "haskell-pandoc-deps", "lib32-old-mesa"]

    def sources(self):
        return ["geo.mirror.pkgbuild.com", "mirror.f4st.host", "ftp.fau.de", "mirrors.tuna.tsinghua.edu.cn",
                "mirror.yandex.ru", "arch.mirror.constant.com", "mirror.aarnet.edu.au", "archlinux.mailtunnel.eu"]

    def count(self):
        return 1337


def activate() -> distro.Distro:
    sysinfo.cpu_percent = lambda interval=0.25: 12.0
    sysinfo.mem_percent = lambda: 94.0
    sysinfo.swap_percent = lambda: 0.0
    sysinfo.disk_percent = lambda path="/": 78.0
    sysinfo.meminfo = lambda: {"MemTotal": 32_768_000, "MemAvailable": 1_966_080}
    sysinfo.uptime_seconds = lambda: 3 * 86400 + 4 * 3600 + 20 * 60
    sysinfo.loadavg = lambda: (3.41, 2.10, 1.87)
    sysinfo.process_count = lambda: 412
    sysinfo.kernel = lambda: "6.17.9-arch1-1"
    sysinfo.cpu_model = lambda: "AMD Ryzen 7 7840U (16)"
    sysinfo.failed_units = lambda: ["bluetooth.service"]
    sysinfo.last_error = lambda: "Dec 02 09:14:03 archbox bluetoothd[812]: Failed to set mode: Blocked through rfkill (0x12)"
    sysinfo.sessions = lambda: ["Hyprland", "GNOME", "KDE Plasma", "Sway"]
    sysinfo.current_session = lambda: "Hyprland"
    sysinfo.shell = lambda: "zsh"
    sysinfo.terminal = lambda: "alacritty"
    sysinfo.identity = lambda: ("patriot", "archbox")
    sysinfo.journal_tail = lambda n=15: [
        "Dec 02 09:12:44 archbox kernel: wlan0: associated with 3c:84:6a:11:22:33",
        "Dec 02 09:12:45 archbox NetworkManager[640]: <info> dhcp4 (wlan0): address 192.168.178.42",
        "Dec 02 09:13:10 archbox systemd[1]: Started Hyprland compositor session for user patriot.",
        "Dec 02 09:14:03 archbox bluetoothd[812]: Failed to set mode: Blocked through rfkill (0x12)",
        "Dec 02 09:15:31 archbox kernel: nvme0n1: p1 p2 p3 mounted partition /boxes/bathroom (classified)",
        "Dec 02 09:16:02 archbox sudo[2201]: patriot : TTY=pts/1 ; PWD=/home/patriot ; COMMAND=/usr/bin/pacman -Syu",
        "Dec 02 09:16:59 archbox systemd[1]: Finished Daily rotation of classified log files.",
    ][-n:]
    pkg.detect = lambda d: _DemoPacman()
    return distro.Distro(id="arch", name="Arch Linux", pretty_name="Arch Linux", omarchy=True)
