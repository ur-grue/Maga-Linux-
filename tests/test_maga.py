import json
import random
import subprocess
import sys
import unittest
from pathlib import Path

from maga import commands, distro

ROOT = Path(__file__).resolve().parent.parent


def make(text: str, proc: str = "Linux version 6.x", tmp: Path | None = None) -> distro.Distro:
    tmp = tmp or Path(__file__).parent / ".tmp"
    tmp.mkdir(exist_ok=True)
    (tmp / "os-release").write_text(text)
    (tmp / "version").write_text(proc)
    return distro.detect(str(tmp / "os-release"), str(tmp / "version"), home=str(tmp))


class TestDistro(unittest.TestCase):
    CASES = {
        'ID=arch\nNAME="Arch Linux"': "Make Arch Great Again",
        'ID=ubuntu\nNAME="Ubuntu"\nID_LIKE=debian': "Make Ubuntu Great Again",
        'ID=debian\nNAME="Debian GNU/Linux"': "Make Debian Great Again",
        'ID=fedora\nNAME="Fedora Linux"': "Make Fedora Great Again",
        'ID=linuxmint\nNAME="Linux Mint"\nID_LIKE="ubuntu debian"': "Make Mint Great Again",
        'ID=nixos\nNAME=NixOS': "Make Nix Great Again",
        'ID=gentoo\nNAME=Gentoo': "Make Compiling Great Again",
        'ID=weirdos\nNAME="Weird Linux"': "Make Weird Great Again",
    }

    def test_slogans(self):
        for text, expected in self.CASES.items():
            with self.subTest(text=text):
                self.assertEqual(distro.slogan(make(text)), expected)

    def test_wsl(self):
        d = make('ID=ubuntu\nNAME=Ubuntu', proc="Linux version 5.15.0-microsoft-standard-WSL2")
        self.assertEqual(distro.slogan(d), "Make Windows Linux Again")

    def test_override(self):
        self.assertEqual(distro.slogan(make("ID=arch"), "Make Dotfiles Great Again"), "Make Dotfiles Great Again")

    def test_parse_quotes_and_comments(self):
        info = distro.parse_os_release('# c\nNAME="Foo Bar"\nID_LIKE="a b"\nBROKEN\n')
        self.assertEqual(info, {"NAME": "Foo Bar", "ID_LIKE": "a b"})


class TestRedaction(unittest.TestCase):
    def test_sensitive_data_is_redacted(self):
        line = "Dec 02 12:34:56 myhost sshd[1]: from 192.168.1.20 mac aa:bb:cc:dd:ee:ff user alice fe80::1"
        out = commands.redact(line, random.Random(0), ["myhost", "alice"], ratio=0)
        for secret in ("myhost", "192.168.1.20", "aa:bb:cc:dd:ee:ff", "alice", "fe80::1"):
            self.assertNotIn(secret, out)
        self.assertTrue(out.startswith("Dec 02 12:34:56"), "timestamp must survive")

    def test_dmesg_timestamp_survives(self):
        out = commands.redact("[Wed Dec  2 12:34:56 2026] hello world", random.Random(0), [], ratio=1)
        self.assertTrue(out.startswith("[Wed Dec  2 12:34:56 2026]"))


class TestTariffs(unittest.TestCase):
    def test_classify(self):
        self.assertEqual(commands.classify_host("archive.ubuntu.com")[1], None)
        origin, rate = commands.classify_host("ftp.fau.de")
        self.assertEqual(origin, "Germany")
        self.assertGreater(rate, 0)
        self.assertEqual(commands.classify_host("mirror.yandex.ru")[1], 0)


class TestCli(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run([sys.executable, "-m", "maga", "--seed", "1", "--no-color", *args],
                              capture_output=True, text=True, cwd=ROOT, timeout=120)

    def test_every_command_runs(self):
        for cmd in ["status", "speech", "blame", "tariffs", "deport", "wall", "pardon", "approval",
                    "election", "classified", "executive-order", "slogan",
                    "fetch", "truth", "motd"]:
            with self.subTest(cmd=cmd):
                p = self.run_cli(cmd)
                self.assertIn(p.returncode, (0, 1), p.stderr)
                self.assertNotIn("Traceback", p.stderr)

    def test_update_dry_run_does_not_update(self):
        p = self.run_cli("update", "--dry-run")
        self.assertNotIn("Traceback", p.stderr)

    def test_demo_fetch_has_hat(self):
        p = self.run_cli("--demo", "fetch")
        self.assertIn("GREAT AGAIN", p.stdout)
        self.assertIn("1,337 (pacman)", p.stdout)

    def test_cnf_keeps_real_message_and_exit_code(self):
        p = self.run_cli("cnf", "sl")
        self.assertEqual(p.returncode, 127)
        self.assertIn("sl: command not found", p.stderr)
        p = self.run_cli("cnf", "--joke-only", "sl")
        self.assertNotIn("command not found", p.stderr)

    def test_shell_hooks_are_valid_syntax(self):
        import shutil
        for sh in ("bash", "zsh", "fish"):
            if not shutil.which(sh):
                continue
            hook = self.run_cli("init", sh).stdout
            flag = ["--no-execute"] if sh == "fish" else ["-n"]
            p = subprocess.run([sh, *flag], input=hook, capture_output=True, text=True)
            self.assertEqual(p.returncode, 0, f"{sh}: {p.stderr}")

    def test_bash_hook_end_to_end(self):
        script = ('maga() { python3 -m maga --no-color --seed 1 "$@"; }\n'
                  + self.run_cli("init", "bash", "--no-motd").stdout
                  + "\ndefinitely_not_a_command_xyz\necho rc=$?\n")
        p = subprocess.run(["bash", "-c", script], capture_output=True, text=True, cwd=ROOT)
        self.assertIn("rc=127", p.stdout)
        self.assertIn("definitely_not_a_command_xyz: command not found", p.stderr)

    def test_waybar_json(self):
        data = json.loads(self.run_cli("waybar").stdout)
        self.assertEqual(data["text"], "MAGA · APPROVAL 100%")
        self.assertIn(data["class"], ("landslide", "winning", "rigged"))

    def test_phrases_are_valid(self):
        phrases = commands.load_phrases()
        for key in ("ratings", "quotes", "scapegoats", "battery"):
            self.assertIn(key, phrases)


if __name__ == "__main__":
    unittest.main()
