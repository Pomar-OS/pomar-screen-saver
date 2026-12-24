[🇧🇷 Português](README.md) · 🇺🇸 English

# Pomar Screen Saver

A screen saver and lock screen like the Mac ones: Landscapes, Photos, Clock, Message and Color, and the password asked at the right time.

Part of **[Pomar OS](https://github.com/Pomar-OS/pomar-os)**, which brings the Mac way of working to any computer running Ubuntu 24.04, especially old Macs. Development happens in `pomar-os`; this repository is a copy synced on every release, for anyone who wants to study or reuse just this program. The interface is in Brazilian Portuguese (in Pomar OS this app is called **Protetor de Tela**).

![Screen Saver](https://raw.githubusercontent.com/Pomar-OS/pomar-os/main/docs/imagens/protetor-de-tela.webp)

## What it does

- Landscapes: the system wallpapers with a Ken Burns effect and crossfades
- Photos from a folder: Ken Burns, Sliding, Floating or Mosaic
- A large thin Clock, a Message that drifts across the screen and Color with rotating gradients
- Show with clock; Preview in the settings
- Start when inactive and Require password with the same choices as macOS
- Does not start during videos (Chrome, VLC, mpv) or when the session is locked
- Lock screen: large clock, blurred desktop wallpaper, picture and name, a pill password field that shakes on a wrong password, battery, Wi-Fi and Now Playing
- Light: the watcher sleeps exactly until it is needed; the saver is animated by the GPU

## Shortcuts

| Shortcut | What it does |
|---|---|
| qualquer tecla ou movimento | dismiss the screen saver |
| Esc (no bloqueio) | hide the password field |
| Enter (no bloqueio) | unlock |

## Use

The easiest way is to install the whole of Pomar OS: see the [install guide](https://github.com/Pomar-OS/pomar-os/blob/main/docs/INSTALL.en.md).

To study or run just this program on Ubuntu 24.04 with KDE Plasma 5, the code is in `src/` (with `src/comum/`, the library shared by the apps). Dependencies for each app are listed in step `75-macos.sh` of pomar-os.

The names shown on screen come from the brand package (`src/comum/marca.py`).

## Tests

The `teste_*.py` files run headless (`QT_QPA_PLATFORM=offscreen`) with fake data and services.

## License and authors

GPL-3.0. Created by **Alan Grossi** and **Claude** (Anthropic), 2026.

