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

    def orphans(self) -> list[str] | None:
        """Unneeded packages. None = could not determine."""
        return None

    def sources(self) -> list[str]:
        """Hostnames packages are imported from."""
        return []

    def count(self) -> int | None:
        return None


class Pacman(Adapter):
    name, binary, families = "pacman", "pacman", ("arch",)

    def update_cmds(self):
        return [[*_priv(), "pacman", "-Syu"]]

    def orphans(self):
        rc, out = run(["pacman", "-Qtdq"])
        if rc in (0, 1):  # pacman exits 1 when there are no orphans
            return out.split()
        return None

    def sources(self):
        hosts = []
        for f in ["/etc/pacman.d/mirrorlist", "/etc/pacman.conf", *glob.glob("/etc/pacman.d/*")]:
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

    def update_cmds(self):
        return [[*_priv(), "apt-get", "update"], [*_priv(), "apt-get", "upgrade"]]

    def orphans(self):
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

    def update_cmds(self):
        return [[*_priv(), "dnf", "upgrade"]]

    def orphans(self):
        rc, out = run(["dnf", "repoquery", "--unneeded", "-q"], timeout=60)
        return out.split() if rc == 0 else None

    def sources(self):
        return _repo_hosts("/etc/yum.repos.d/*.repo")

    def count(self):
        rc, out = run(["rpm", "-qa"])
        return len(out.split()) if rc == 0 else None


class Zypper(Adapter):
    name, binary, families = "zypper", "zypper", ("suse", "opensuse")

    def update_cmds(self):
        return [[*_priv(), "zypper", "update"]]

    def orphans(self):
        rc, out = run(["zypper", "--quiet", "packages", "--orphaned"], timeout=60)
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

    def available(self):
        return bool(shutil.which("nixos-rebuild") or shutil.which("nix-env"))

    def update_cmds(self):
        if shutil.which("nixos-rebuild"):
            return [[*_priv(), "nixos-rebuild", "switch", "--upgrade"]]
        return [["nix-channel", "--update"], ["nix-env", "-u"]]

    def orphans(self):
        rc, out = run(["nix-store", "--gc", "--print-dead"], timeout=120)
        return out.split() if rc == 0 else None

    def sources(self):
        rc, out = run(["nix-channel", "--list"])
        hosts = [h for line in out.splitlines() for tok in line.split() if (h := _host(tok))]
        return hosts or ["cache.nixos.org"]


class Portage(Adapter):
    name, binary, families = "portage", "emerge", ("gentoo",)

    def update_cmds(self):
        return [[*_priv(), "emerge", "--sync"], [*_priv(), "emerge", "-avuDN", "@world"]]

    def orphans(self):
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


ADAPTERS: list[type[Adapter]] = [Pacman, Apt, Dnf, Zypper, Nix, Portage]


def detect(d: Distro) -> Adapter | None:
    instances = [cls() for cls in ADAPTERS]
    for a in instances:  # first: the one that matches the distro family
        if set(a.families) & set(d.family) and a.available():
            return a
    for a in instances:  # then: whatever is installed
        if a.available():
            return a
    return None
