from __future__ import annotations

import json
import os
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

    def test_redaction_fqdn_case_ipv6_prefix(self):
        line = "Dec 02 10:00:00 BOX.example.org x: box 2a02:8070:abcd::1 al AL"
        out = commands.redact(line, random.Random(0), ["box.example.org", "box", "al"], ratio=0)
        for leak in ("BOX", "box", "2a02", "8070", " al", " AL"):
            self.assertNotIn(leak, out)

    def test_dmesg_timestamp_survives(self):
        out = commands.redact("[Wed Dec  2 12:34:56 2026] hello world", random.Random(0), [], ratio=1)
        self.assertTrue(out.startswith("[Wed Dec  2 12:34:56 2026]"))


class TestArgs(unittest.TestCase):
    def test_flags_after_command_and_validation(self):
        p = subprocess.run([sys.executable, "-m", "maga", "fetch", "--demo", "--no-color"],
                           capture_output=True, text=True, cwd=ROOT)
        self.assertEqual(p.returncode, 0, p.stderr)
        p = subprocess.run([sys.executable, "-m", "maga", "classified", "-n", "0"],
                           capture_output=True, text=True, cwd=ROOT)
        self.assertEqual(p.returncode, 2)

    def test_demo_update_never_runs_anything(self):
        p = subprocess.run([sys.executable, "-m", "maga", "--demo", "--no-color", "update"],
                           capture_output=True, text=True, cwd=ROOT)
        self.assertEqual(p.returncode, 0)
        self.assertIn("Dry run", p.stdout)


class TestHealth(unittest.TestCase):
    def test_human_bytes(self):
        from maga import health
        self.assertEqual(health.human_bytes(512), "512 B")
        self.assertEqual(health.human_bytes(3 * 2 ** 30), "3.0 GiB")

    def test_real_briefing_is_well_formed(self):
        p = subprocess.run([sys.executable, "-m", "maga", "briefing", "--json"],
                           capture_output=True, text=True, cwd=ROOT, timeout=120)
        data = json.loads(p.stdout)
        self.assertIn(data["worst"], ("ok", "info", "warn", "crit"))
        self.assertEqual(p.returncode, 1 if data["worst"] == "crit" else 0)
        for f in data["findings"]:
            self.assertIn(f["level"], ("ok", "info", "warn", "crit"))
            self.assertTrue(f["fact"])

    def test_listeners_parse_real_proc(self):
        from maga import health
        for l in health.listeners():
            self.assertIn(l.proto, ("tcp", "udp"))
            self.assertTrue(0 < l.port < 65536)

    def test_dir_size_counts_and_never_follows_symlinks(self):
        import tempfile
        from maga import health
        with tempfile.TemporaryDirectory() as d:
            Path(d, "f").write_bytes(b"x" * 100_000)
            os.symlink("/usr", os.path.join(d, "link"))
            size, complete = health.dir_size(d)
            self.assertTrue(complete)
            self.assertGreaterEqual(size, 100_000)
            self.assertLess(size, 10_000_000)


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

    def test_every_command_every_seed_in_demo(self):
        # In-process for speed: catches format-string bugs that only show with certain phrases.
        import contextlib
        import io
        from maga import cli
        cmds = [["briefing"], ["doge"], ["wall"], ["status"], ["speech"], ["blame"], ["tariffs"], ["drain"], ["pardon"], ["approval"],
                ["election"], ["classified"], ["executive-order"], ["fetch"], ["truth"], ["motd"],
                ["rally", "-s", "0"], ["debate", "sh", "bash"], ["cnf", "gti"], ["cnf", "apt"]]
        for seed in range(12):
            for cmd in cmds:
                with self.subTest(seed=seed, cmd=cmd):
                    buf = io.StringIO()
                    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(io.StringIO()):
                        rc = cli.main(["--demo", "--no-color", "--seed", str(seed), *cmd])
                    self.assertIn(rc, (0, 1, 127) if cmd == ["briefing"] else (0, 127))

    def test_demo_fetch_has_hat(self):
        p = self.run_cli("--demo", "fetch")
        self.assertIn("GREAT AGAIN", p.stdout)
        self.assertIn("1,337 (pacman)", p.stdout)

    def test_cnf_keeps_real_message_and_exit_code(self):
        p = self.run_cli("cnf", "--shell", "bash", "sl")   # pin the shell: $SHELL varies
        self.assertEqual(p.returncode, 127)
        self.assertIn("sl: command not found", p.stderr)
        p = self.run_cli("cnf", "--joke-only", "sl")
        self.assertNotIn("command not found", p.stderr)

    def test_shell_hooks_are_valid_syntax(self):
        import shutil
        for sh in ("bash", "zsh", "fish", "sh"):
            if not shutil.which(sh):
                continue
            hook = self.run_cli("init", sh).stdout
            flag = ["--no-execute"] if sh == "fish" else ["-n"]
            runner = "dash" if sh == "sh" and shutil.which("dash") else sh
            p = subprocess.run([runner, *flag], input=hook, capture_output=True, text=True)
            self.assertEqual(p.returncode, 0, f"{sh}: {p.stderr}")

    def test_bash_hook_survives_double_source_and_missing_maga(self):
        hook = self.run_cli("init", "bash", "--no-motd").stdout
        # sourced twice, then a typo: must not recurse
        script = 'maga() { python3 -m maga --no-color --seed 1 "$@"; }\n' + hook + "\n" + hook + "\nslx\necho rc=$?\n"
        p = subprocess.run(["bash", "-c", script], capture_output=True, text=True, cwd=ROOT, timeout=20)
        self.assertIn("rc=127", p.stdout)
        # maga not installed at all: plain real message, no recursion
        p = subprocess.run(["env", "-i", "PATH=/usr/bin:/bin", "bash", "-c", hook + "\nslx\necho rc=$?\n"],
                           capture_output=True, text=True, timeout=20)
        self.assertIn("rc=127", p.stdout)
        self.assertIn("bash: slx: command not found", p.stderr)

    def test_motd_line_is_safe_under_set_e(self):
        hook = self.run_cli("init", "bash").stdout
        p = subprocess.run(["bash", "-ec", hook + "\necho survived"], capture_output=True, text=True,
                           stdin=subprocess.DEVNULL, timeout=20)
        self.assertIn("survived", p.stdout)

    def test_bash_hook_end_to_end(self):
        script = ('maga() { python3 -m maga --no-color --seed 1 "$@"; }\n'
                  + self.run_cli("init", "bash", "--no-motd").stdout
                  + "\ndefinitely_not_a_command_xyz\necho rc=$?\n")
        p = subprocess.run(["bash", "-c", script], capture_output=True, text=True, cwd=ROOT)
        self.assertIn("rc=127", p.stdout)
        self.assertIn("definitely_not_a_command_xyz: command not found", p.stderr)

    def test_react_lines(self):
        ctx = commands.Ctx.__new__(commands.Ctx)
        ctx.phrases, ctx.rng = commands.load_phrases(), random.Random(1)
        line = lambda rc, cmd, d=0: commands.react_line(ctx, rc, d, cmd)  # noqa: E731
        self.assertIsNone(line(0, "ls"))                       # success: silence
        self.assertIsNone(line(127, "sl"))                     # the cnf hook owns 127
        self.assertIsNone(line(1, "grep foo bar"))             # "no match" is not a failure
        self.assertIsNone(line(0, "vim x", 500))               # editors are slow on purpose
        self.assertIsNotNone(line(1, "make"))
        self.assertIsNotNone(line(0, "sudo env A=1 make -j8", 120))
        self.assertEqual(commands.real_command("sudo -E env X=1 /usr/bin/pacman -Syu"), "pacman")
        for seed in range(30):  # every bucket formats cleanly
            ctx.rng = random.Random(seed)
            for rc, cmd, d in ((1, "git push", 0), (2, "cargo build", 0), (130, "x", 0), (126, "x", 0),
                               (137, "x", 0), (139, "x", 0), (1, "x", 40), (0, "x", 4000)):
                self.assertNotIn("{", line(rc, cmd, d))

    def test_react_never_changes_anything(self):
        p = self.run_cli("react", "--rc", "2", "--", "make", "all")
        self.assertEqual(p.returncode, 0)
        self.assertEqual(p.stdout, "")                        # comments go to stderr only
        self.assertIn("★", p.stderr)

    def test_reactions_in_real_interactive_shells(self):
        import pty
        import select
        import shutil
        import tempfile
        tmp = Path(tempfile.mkdtemp(dir=ROOT / "tests"))
        (tmp / "maga").write_text(f'#!/bin/sh\nPYTHONPATH="{ROOT}" exec "{sys.executable}" -m maga --no-color "$@"\n')
        (tmp / "maga").chmod(0o755)
        argv = {"bash": ["bash", "--norc", "-i"], "zsh": ["zsh", "-f", "-i"], "fish": ["fish", "--no-config", "-i"]}
        for sh, cmd in argv.items():
            if not shutil.which(sh):
                continue
            with self.subTest(shell=sh):
                hook = tmp / f"hook.{sh}"
                hook.write_text(self.run_cli("init", sh, "--no-motd").stdout)
                pid, fd = pty.fork()
                if pid == 0:
                    os.environ["PATH"] = f"{tmp}:{os.environ['PATH']}"
                    os.execvp(cmd[0], cmd)
                out = b""
                for line in (f"source {hook}", "true", "grep -q x /dev/null", "ls /nonexistent_maga",
                             "true", "exit"):
                    os.write(fd, (line + "\r").encode())
                    deadline = __import__("time").time() + 4
                    while __import__("time").time() < deadline:
                        if select.select([fd], [], [], 0.2)[0]:
                            try:
                                out += os.read(fd, 65536)
                            except OSError:
                                break
                os.waitpid(pid, 0)
                stars = [x for x in out.decode(errors="replace").splitlines() if "★" in x]
                self.assertEqual(len(stars), 1, out.decode(errors="replace")[-2000:])
        shutil.rmtree(tmp, ignore_errors=True)

    def test_integrations(self):
        import shutil
        sudoers = self.run_cli("init", "sudo").stdout
        self.assertIn("passprompt_override", sudoers)
        visudo = shutil.which("visudo") or ("/usr/sbin/visudo" if os.path.exists("/usr/sbin/visudo") else None)
        if visudo:
            f = ROOT / "tests" / ".tmp" / "maga.sudoers"
            f.parent.mkdir(exist_ok=True)
            f.write_text(sudoers)
            p = subprocess.run([visudo, "-cf", str(f)], capture_output=True, text=True)
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn("Sad!", self.run_cli("init", "sudo-lecture").stdout + sudoers)
        pac = self.run_cli("init", "pacman").stdout
        self.assertEqual(pac.count("[Trigger]"), 3)
        self.assertIn("NeedsTargets", pac)
        self.assertIn("DPkg::Post-Invoke", self.run_cli("init", "apt").stdout)
        p = subprocess.run([sys.executable, "-m", "maga", "hook", "upgrade"], input="linux\nmesa\nnvidia-utils\n",
                           capture_output=True, text=True, cwd=ROOT)
        self.assertEqual(p.returncode, 0)
        self.assertIn("3 packages", p.stdout)
        self.assertIn("reboot", p.stdout.lower())
        p = subprocess.run([sys.executable, "-m", "maga", "hook", "remove"], input="", capture_output=True,
                           text=True, cwd=ROOT)
        self.assertEqual((p.returncode, p.stdout), (0, ""))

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
