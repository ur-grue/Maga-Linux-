"""Package manager adapters. They do the real work; we only do the talking."""

from __future__ import annotations

import configparser
import glob
import os
import re
import shutil
from pathlib import Path
from urllib.parse import urlparse

from .distro import Distro
from .sysinfo import run


def _priv() -> list[str]:
    if os.geteuid() == 0:
        return []
    for tool in ("sudo", "doas", "run0"):
        if shutil.which(tool):
            return [tool]
    return []


def _lines(path: str) -> list[str]:
    try:
        return Path(path).read_text(errors="replace").splitlines()
    except OSError:
        return []


def _host(url: str) -> str | None:
    url = url.strip()
    if "://" not in url:
        return None
    host = urlparse(url.replace("$", "")).hostname
    return host.lower() if host else None


class Adapter:
    name = "generic"
    binary = ""
    families: tuple[str, ...] = ()

    def available(self) -> bool:
        return bool(shutil.which(self.binary))

    def update_cmds(self) -> list[list[str]]:
        raise NotImplementedError

    cache_dir: str | None = None

    def orphans(self) -> list[str] | None:
        """Unneeded packages. None = could not determine. Cached per run (can be slow)."""
        if not hasattr(self, "_orphan_cache"):
            self._orphan_cache = self._orphans()
        return self._orphan_cache

    def _orphans(self) -> list[str] | None:
        return None

    def pending(self) -> list[str] | None:
        """Pending updates from local metadata (no network). None = can't tell."""
        return None

    def pending_hint(self) -> str:
        return ""

    def clean_cache_cmd(self) -> str:
        return ""

    def remove_orphans_cmd(self) -> str:
        return ""

    def merge_configs_cmd(self) -> str:
        return ""

    def foreign(self) -> list[str] | None:
        """Installed packages that came from no configured repository (e.g. the AUR)."""
        return None

    def sources(self) -> list[str]:
        """Hostnames packages are imported from."""
        return []

    def count(self) -> int | None:
        return None


class Pacman(Adapter):
    name, binary, families = "pacman", "pacman", ("arch",)

    cache_dir = "/var/cache/pacman/pkg"

    def pending(self):
        if not shutil.which("checkupdates"):
            return None
        rc, out = run(["checkupdates", "--nocolor"], timeout=60)
        if rc == 2:  # no updates
            return []
        return [l.split()[0] for l in out.splitlines() if l.strip()] if rc == 0 else None

    def pending_hint(self):
        return "sudo pacman -S pacman-contrib   # provides checkupdates"

    def clean_cache_cmd(self):
        return "sudo paccache -rk2   # keep 2 versions" if shutil.which("paccache") else "sudo pacman -Sc"

    def remove_orphans_cmd(self):
        return "sudo pacman -Rns $(pacman -Qtdq)"

    def update_cmds(self):
        for helper in ("paru", "yay"):  # AUR helpers elevate themselves and update the AUR too
            if shutil.which(helper):
                return [[helper, "-Syu"]]
        return [[*_priv(), "pacman", "-Syu"]]

    def foreign(self):
        rc, out = run(["pacman", "-Qmq"])
        return out.split() if rc in (0, 1) else None

    def merge_configs_cmd(self):
        return "sudo pacdiff   # from pacman-contrib"

    def _orphans(self):
        rc, out = run(["pacman", "-Qtdq"])
        if rc in (0, 1):  # pacman exits 1 when there are no orphans
            return out.split()
        return None

    def sources(self):
        hosts = []
        files = dict.fromkeys(["/etc/pacman.conf", *sorted(glob.glob("/etc/pacman.d/*"))])
        for f in (f for f in files if not f.endswith((".pacnew", ".pacsave"))):
            for line in _lines(f):
                m = re.match(r"\s*Server\s*=\s*(\S+)", line)
                if m and (h := _host(m.group(1))):
                    hosts.append(h)
        return hosts

    def count(self):
        rc, out = run(["pacman", "-Qq"])
        return len(out.split()) if rc == 0 else None


class Apt(Adapter):
    name, binary, families = "apt", "apt-get", ("debian", "ubuntu")

    cache_dir = "/var/cache/apt/archives"

    def pending(self):
        rc, out = run(["apt", "list", "--upgradable"], timeout=60)
        if rc != 0:
            return None
        return [l.split("/")[0] for l in out.splitlines() if "/" in l and "[upgradable" in l]

    def clean_cache_cmd(self):
        return "sudo apt-get clean"

    def remove_orphans_cmd(self):
        return "sudo apt autoremove"

    def update_cmds(self):
        return [[*_priv(), "apt-get", "update"], [*_priv(), "apt-get", "upgrade"]]

    def _orphans(self):
        rc, out = run(["apt-get", "--dry-run", "autoremove"])
        if rc != 0:
            return None
        return [l.split()[1] for l in out.splitlines() if l.startswith("Remv ")]

    def sources(self):
        hosts = []
        files = ["/etc/apt/sources.list", *glob.glob("/etc/apt/sources.list.d/*")]
        for f in files:
            for line in _lines(f):
                line = line.strip()
                if line.startswith("#"):
                    continue
                if line.startswith(("deb ", "deb-src ")):
                    for tok in line.split():
                        if h := _host(tok):
                            hosts.append(h)
                            break
                elif line.startswith("URIs:"):
                    hosts += [h for tok in line[5:].split() if (h := _host(tok))]
        return hosts

    def count(self):
        rc, out = run(["dpkg-query", "-W", "-f", ".\n"])
        return len(out.split()) if rc == 0 else None


def _repo_hosts(pattern: str, keys=("baseurl", "metalink", "mirrorlist")) -> list[str]:
    hosts = []
    for f in glob.glob(pattern):
        cp = configparser.ConfigParser(interpolation=None, strict=False)
        try:
            cp.read(f)
        except configparser.Error:
            continue
        for sec in cp.sections():
            if cp.get(sec, "enabled", fallback="1").strip() not in ("1", "yes", "true"):
                continue
            for k in keys:
                for url in cp.get(sec, k, fallback="").split():
                    if h := _host(url):
                        hosts.append(h)
    return hosts


class Dnf(Adapter):
    name, binary, families = "dnf", "dnf", ("fedora", "rhel", "centos")

    cache_dir = "/var/cache/dnf"

    def pending(self):
        rc, out = run(["dnf", "check-update", "-q", "--cacheonly"], timeout=60)
        if rc == 0:
            return []
        if rc == 100:
            return [l.split()[0] for l in out.splitlines() if l.strip() and not l.startswith(" ")]
        return None

    def clean_cache_cmd(self):
        return "sudo dnf clean packages"

    def merge_configs_cmd(self):
        return "sudo rpmconf -a"

    def remove_orphans_cmd(self):
        return "sudo dnf autoremove"

    def update_cmds(self):
        return [[*_priv(), "dnf", "upgrade"]]

    def _orphans(self):
        rc, out = run(["dnf", "repoquery", "--unneeded", "-q"], timeout=60)
        return out.split() if rc == 0 else None

    def sources(self):
        return _repo_hosts("/etc/yum.repos.d/*.repo")

    def count(self):
        rc, out = run(["rpm", "-qa"])
        return len(out.split()) if rc == 0 else None


class Zypper(Adapter):
    name, binary, families = "zypper", "zypper", ("suse", "opensuse")

    cache_dir = "/var/cache/zypp/packages"

    def pending(self):
        rc, out = run(["zypper", "--quiet", "--no-refresh", "list-updates"], timeout=60)
        if rc != 0:
            return None
        return [c[2].strip() for c in (l.split("|") for l in out.splitlines()) if len(c) > 3 and c[0].strip() == "v"]

    def clean_cache_cmd(self):
        return "sudo zypper clean"

    def remove_orphans_cmd(self):
        return "sudo zypper rm --clean-deps <packages>   # review the list first"

    def update_cmds(self):
        return [[*_priv(), "zypper", "update"]]

    def _orphans(self):
        rc, out = run(["zypper", "--quiet", "--no-refresh", "packages", "--unneeded"], timeout=60)
        if rc != 0:
            return None
        names = []
        for line in out.splitlines():
            cols = [c.strip() for c in line.split("|")]
            if len(cols) >= 4 and cols[0] in ("i", "i+"):
                names.append(cols[2])
        return names

    def sources(self):
        return _repo_hosts("/etc/zypp/repos.d/*.repo", keys=("baseurl",))

    def count(self):
        rc, out = run(["rpm", "-qa"])
        return len(out.split()) if rc == 0 else None


class Nix(Adapter):
    name, binary, families = "nix", "nix-env", ("nixos",)

    def pending_hint(self):
        return "nix flake update / sudo nixos-rebuild switch --upgrade"

    def remove_orphans_cmd(self):
        return "nix-collect-garbage -d"

    def available(self):
        return bool(shutil.which("nixos-rebuild") or shutil.which("nix-env"))

    def update_cmds(self):
        if shutil.which("nixos-rebuild"):
            return [[*_priv(), "nixos-rebuild", "switch", "--upgrade"]]
        return [["nix-channel", "--update"], ["nix-env", "-u"]]

    def _orphans(self):
        rc, out = run(["nix-store", "--gc", "--print-dead"], timeout=120)
        return out.split() if rc == 0 else None

    def sources(self):
        rc, out = run(["nix-channel", "--list"])
        hosts = [h for line in out.splitlines() for tok in line.split() if (h := _host(tok))]
        return hosts or ["cache.nixos.org"]


class Portage(Adapter):
    name, binary, families = "portage", "emerge", ("gentoo",)

    cache_dir = "/var/cache/distfiles"

    def clean_cache_cmd(self):
        return "sudo eclean-dist   # from app-portage/gentoolkit"

    def remove_orphans_cmd(self):
        return "sudo emerge --ask --depclean"

    def update_cmds(self):
        return [[*_priv(), "emerge", "--sync"], [*_priv(), "emerge", "-avuDN", "@world"]]

    def _orphans(self):
        rc, out = run(["emerge", "--pretend", "--quiet", "--depclean"], timeout=300)
        if rc != 0:
            return None
        return re.findall(r"^\s*([\w+.-]+/[\w+.-]+)", out, re.M)

    def sources(self):
        hosts = []
        for line in _lines("/etc/portage/make.conf"):
            if line.startswith("GENTOO_MIRRORS"):
                hosts += [h for tok in line.split("=", 1)[1].strip("\"' ").split() if (h := _host(tok))]
        return hosts or ["distfiles.gentoo.org"]


class Apk(Adapter):
    name, binary, families = "apk", "apk", ("alpine",)

    cache_dir = "/var/cache/apk"

    def pending(self):
        rc, out = run(["apk", "version", "-l", "<"])
        if rc != 0:
            return None
        return [l.split()[0] for l in out.splitlines()[1:] if l.strip()]

    def clean_cache_cmd(self):
        return "sudo apk cache clean"

    def update_cmds(self):
        return [[*_priv(), "apk", "update"], [*_priv(), "apk", "upgrade"]]

    def sources(self):
        return [h for line in _lines("/etc/apk/repositories")
                if not line.strip().startswith("#") and (h := _host(line))]

    def count(self):
        rc, out = run(["apk", "info"])
        return len(out.split()) if rc == 0 else None


class Xbps(Adapter):
    name, binary, families = "xbps", "xbps-install", ("void",)

    cache_dir = "/var/cache/xbps"

    def pending(self):
        rc, out = run(["xbps-install", "-Mun"], timeout=60)
        if rc not in (0, 6):
            return None
        return [l.split()[0] for l in out.splitlines() if l.strip()]

    def clean_cache_cmd(self):
        return "sudo xbps-remove -O"

    def remove_orphans_cmd(self):
        return "sudo xbps-remove -o"

    def update_cmds(self):
        return [[*_priv(), "xbps-install", "-Su"]]

    def _orphans(self):
        rc, out = run(["xbps-query", "-O"])
        return [l.split()[1] for l in out.splitlines() if len(l.split()) > 1] if rc == 0 else None

    def sources(self):
        hosts = []
        for f in glob.glob("/etc/xbps.d/*.conf") + glob.glob("/usr/share/xbps.d/*.conf"):
            for line in _lines(f):
                if line.strip().startswith("repository=") and (h := _host(line.split("=", 1)[1])):
                    hosts.append(h)
        return hosts or ["repo-default.voidlinux.org"]

    def count(self):
        rc, out = run(["xbps-query", "-l"])
        return len(out.splitlines()) if rc == 0 else None


ADAPTERS: list[type[Adapter]] = [Pacman, Apt, Dnf, Zypper, Nix, Portage, Apk, Xbps]


def detect(d: Distro) -> Adapter | None:
    instances = [cls() for cls in ADAPTERS]
    for a in instances:  # first: the one that matches the distro family
        if set(a.families) & set(d.family) and a.available():
            return a
    for a in instances:  # then: whatever is installed
        if a.available():
            return a
    return None
