# Omarchy / Waybar integration

Works with any Waybar setup; Omarchy is just where it looks best.

## 1. Waybar module

Add to `~/.config/waybar/config.jsonc`:

```jsonc
"modules-right": ["custom/maga", "clock"],

"custom/maga": {
  "exec": "maga waybar",
  "return-type": "json",
  "interval": 10,
  "on-click": "omarchy-launch-floating-terminal-with-presentation maga status || alacritty -e sh -c 'maga status; read'"
}
```

Append `waybar.css` from this directory to `~/.config/waybar/style.css`, then reload Waybar
(`omarchy-restart-waybar` on Omarchy, or `pkill -SIGUSR2 waybar`).

The module text always reads **MAGA · APPROVAL 100%**. The CSS class (`landslide`,
`winning`, `rigged`) and the tooltip are driven by the *honest* health score, so the
colour quietly tells you the truth.

## 2. Press releases (mako / any notification daemon)

```bash
mkdir -p ~/.config/systemd/user
cp maga-notify.service maga-notify.timer ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable --now maga-notify.timer
```

The unit expects `maga` at `~/.local/bin/maga` (pipx/pip --user). If yours lives elsewhere,
adjust `ExecStart` (`which maga`). The AUR package installs the units with the right path.

Every two minutes `maga notify` checks battery, disk and failed units, and issues an
official statement via `notify-send` when something happens. Cooldowns prevent spam.
Test it with `maga notify --test`.
