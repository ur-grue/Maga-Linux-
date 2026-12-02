"""Demo mode: sample data from a typical, heavily loaded Arch box.

Used for README screenshots and `--demo`. Everything else in maga uses real data.
"""

from __future__ import annotations

from . import distro, pkg, sysinfo


class _DemoPacman(pkg.Pacman):
    def available(self):
        return True

    def orphans(self):
        return ["python-pip-legacy", "electron25", "gnome-weather", "haskell-pandoc-deps", "lib32-old-mesa"]

    def sources(self):
        return ["geo.mirror.pkgbuild.com", "mirror.f4st.host", "ftp.fau.de", "mirrors.tuna.tsinghua.edu.cn",
                "mirror.yandex.ru", "arch.mirror.constant.com", "mirror.aarnet.edu.au", "archlinux.mailtunnel.eu"]

    def count(self):
        return 1337

    def foreign(self):
        return ["yay-bin", "visual-studio-code-bin", "spotify", "hyprshot", "ttf-ms-fonts", "zoom"]

    def update_cmds(self):
        return [["yay", "-Syu"]]

    def pending(self):
        return ["linux", "linux-headers", "mesa", "firefox", "hyprland", "python", "systemd"] + \
            [f"lib{n}" for n in ("x11", "drm", "png", "xml2", "ssh2", "uv", "va", "girepository",
                                 "nghttp2", "inih", "adwaita", "sodium", "tasn1", "proxy", "seccomp", "evdev")]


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
    sysinfo.failed_units = lambda strict=False: ["bluetooth.service"]
    sysinfo.last_error = lambda: "Dec 02 09:14:03 archbox bluetoothd[812]: Failed to set mode: Blocked through rfkill (0x12)"
    sysinfo.sessions = lambda: ["Hyprland", "GNOME", "KDE Plasma", "Sway"]
    sysinfo.current_session = lambda: "Hyprland"
    sysinfo.shell = lambda: "zsh"
    sysinfo.terminal = lambda: "alacritty"
    sysinfo.identity = lambda: ("patriot", "archbox")
    sysinfo.secrets = lambda: ["patriot", "archbox"]
    sysinfo.journal_tail = lambda n=15: [
        "Dec 02 09:12:44 archbox kernel: wlan0: associated with 3c:84:6a:11:22:33",
        "Dec 02 09:12:45 archbox NetworkManager[640]: <info> dhcp4 (wlan0): address 192.168.178.42",
        "Dec 02 09:13:10 archbox systemd[1]: Started Hyprland compositor session for user patriot.",
        "Dec 02 09:14:03 archbox bluetoothd[812]: Failed to set mode: Blocked through rfkill (0x12)",
        "Dec 02 09:15:31 archbox kernel: nvme0n1: p1 p2 p3 mounted partition /boxes/bathroom (classified)",
        "Dec 02 09:16:02 archbox sudo[2201]: patriot : TTY=pts/1 ; PWD=/home/patriot ; COMMAND=/usr/bin/pacman -Syu",
        "Dec 02 09:16:59 archbox systemd[1]: Finished Daily rotation of classified log files.",
    ][-n:]
    sysinfo.cores = lambda: 16
    pkg.detect = lambda d: _DemoPacman()
    sysinfo.unit_result = lambda u: "exit-code (status 1) since Tue 2026-12-02 09:14:03 CET"
    from . import commands, health
    commands.firewall_status = lambda: ("nftables", False, "0 rules")
    health.listeners = lambda: [
        health.Listener("tcp", "0.0.0.0", 22, "sshd"),
        health.Listener("tcp", "0.0.0.0", 8080, "python3"),
        health.Listener("udp", "0.0.0.0", 5353, "avahi-daemon"),
        health.Listener("tcp", "127.0.0.1", 5432, "postgres"),
    ]
    health.config_drift = lambda root="/etc", budget=2.0: [
        "/etc/pacman.conf.pacnew", "/etc/pacman.d/mirrorlist.pacnew", "/etc/locale.gen.pacnew"]
    health.journal_usage = lambda: int(3.8 * 2 ** 30)
    fake_sizes = {"pacman": 9.4, ".cache": 6.1, "Trash": 2.3, "coredump": 0.7}
    health.dir_size = lambda path, budget=3.0: (
        int(next((v for k, v in fake_sizes.items() if k in path), 0) * 2 ** 30), True)
    health._isdir = lambda p: any(k in str(p) for k in fake_sizes)
    health.check_disks = lambda: [
        health.Finding("disk", "ok", "/ is 78% full (402.6 GiB free)."),
        health.Finding("disk", "ok", "/boot is 41% full (602.3 MiB free)."),
    ]
    health.check_reboot = lambda: health.Finding(
        "reboot", "warn", "Reboot required: running kernel 6.17.9-arch1-1 is no longer installed "
        "(modules missing).", "systemctl reboot")
    return distro.Distro(id="arch", name="Arch Linux", pretty_name="Arch Linux", omarchy=True)
