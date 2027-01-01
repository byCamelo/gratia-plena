# Gratia Plena

*Ad Majorem Dei Gloriam*

A KDE Plasma theme I made for my own Fedora desktop. Dark, quiet and blue all over,
because blue is Our Lady's color.

![Desktop](docs/images/desktop.jpg)

It started as "I just want a nicer panel" and kind of got out of hand. Now it's a whole
desktop: panel, menu, calendar, music player, icons, window decorations, terminal, a living
wallpaper and a lock screen.

## What's in it

- **Panel**: small, floating and centered. Grows as you open apps.
- **App menu**: my own, with search, favorites and categories. There are Latin prayers in the
  background, so faint you may not notice them at first.
- **Clock and calendar**: with a ring that shows which canonical hour you're in.
- **Mini player**: drops down from the top of the screen and works with anything that speaks
  MPRIS (Spotify, browsers, VLC...). No music, no player: it stays out of the way.
- **Icons**: navy, cobalt and silver for the apps, thin white lines for the system.
- **Wallpaper**: Our Lady of Sorrows. The haze drifts, the dust floats, and the tint follows
  the time of day. Her face never moves, on purpose.
- **Lock screen**: a baroque church, with the clock sitting inside the altar's arch.
- **Terminal**: Konsole colors, a clean prompt with the git branch, and the same prayers.
- **Animations**: one KWin effect, so menus and windows all move the same way.

| Lock screen | Icons |
| --- | --- |
| ![Lock screen](docs/images/lock-screen.jpg) | ![Icons](docs/images/icons.jpg) |

## Installing

I built this for **Plasma 6.8 on Fedora 44, Wayland, 1920×1080**. It may work elsewhere, but
that's the only setup I've tested.

You'll need these fonts and tools:

```bash
sudo dnf install rsms-inter-fonts jetbrains-mono-fonts catharsis-cormorant-garamond-fonts python3-fonttools
```

Then grab the code and run the installer:

```bash
git clone https://github.com/byCamelo/gratia-plena.git
cd gratia-plena
./install.sh
```

It builds everything, **backs up your current setup** and applies the theme to your session.
No root needed. If something goes wrong halfway, it puts everything back.

Running it again updates the theme, and it won't touch settings you changed yourself.

## Uninstalling

```bash
./uninstall.sh
```

Deleted this folder already? No problem, there's a copy of the uninstaller here:

```bash
~/.local/share/gratiaplena/desinstalar.sh
```

Either way you go back to what you had before.

## Locked out?

The lock screen is the one part of a theme that can really ruin your day, so I was extra
careful with it. But just in case: press Ctrl+Alt+F3, log in and run

```bash
loginctl unlock-session $(loginctl show-user $USER -p Display --value)
```

## Poking around

| Folder | What it has |
| --- | --- |
| `paleta.json` | every color, in one place |
| `gerar.py`, `gratia/` | the Python code that builds the theme and installs it |
| `tema/` | the QML, JavaScript, shader and finished images |
| `arte/` | the programs that made the images, in C and Python |
| `testes/` | the tests, and there are quite a few |
| `docs/` | design notes, in Portuguese |

Names in the code are in Portuguese, comments are in English. Yes, it's a bit of a mix.

To build without installing anything:

```bash
python3 gerar.py
```

To run the tests (they never touch your real desktop):

```bash
python3 -m unittest discover -s testes -t .
```

## Credits

- The line icons that aren't mine, and the small folders, come from KDE's **Breeze**.
- The clock font, **Gratia Serif**, is built on your machine from **Cormorant Garamond**
  (SIL Open Font License), with lining figures.
- The text font is **Inter** and the terminal uses **JetBrains Mono**.
- App logos belong to their owners. I only redrew them in blue.
- I found the photos used for the wallpaper and the lock screen online and don't own them. If
  one of them is yours, tell me and I'll credit you or take it down.

## License

The code is [MIT](LICENSE): download it, use it, change it, share it. The two photos and the
app logos aren't mine to license, so they're not covered by it.
