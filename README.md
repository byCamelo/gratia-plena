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
- **App menu**: my own, with search, favorites and categories. The background is a page of an old
  Latin Bible, open at the Magnificat, so faint you may not notice it at first.
- **Clock and calendar**: with a ring that shows which canonical hour you're in, the mysteries of the
  rosary for the day, and the feasts of Our Lady in gold. Point at one to see its name.
- **Mini player**: drops down from the top of the screen and works with anything that speaks
  MPRIS (Spotify, browsers, VLC...). No music, no player: it stays out of the way. The
  cover is the whole player, like a painting in a dark room, and a light crosses it as the song
  goes on. Pause, and the light goes out.
- **Notifications**: the news comes by an angel. Your message on the dark side, and on the other the
  clouds of the dome, with a light that moves while there's time to read. Plasma still does all the
  work behind it. Right click shows its own version.
- **Icons**: every app keeps its own logo, traced and painted in navy, cobalt and silver. Thin white
  lines for the system.
- **System Settings**: its own style, with soft corners, almost no borders and line icons all the
  way down the sidebar. It needs `plasma-union`, and only Settings uses it.
- **Wallpaper**: Our Lady of Sorrows, in 4K. The haze drifts, the dust floats, and the tint
  follows the time of day. Her face never moves, on purpose. When a window covers the screen,
  everything stops and the computer rests.
- **Gospel of the day**: a verse of it in the corner of the desktop, in your system's language
  (English, Portuguese, Spanish, French, German, Russian, or Latin for everyone else). The liturgical
  calendar is worked out on your machine, so it never goes online. The wallpaper's settings let you
  pick another language just for the verse, or turn it off.
- **Lock screen**: a baroque church, with the clock sitting inside the altar's arch.
- **Login screen** (optional): the same church. Start typing and a rosary lights up around your
  photo, one bead per letter.
- **Terminal**: Konsole colors, a clean prompt, and the same Bible behind it.
  Greet her with `ave` and see what happens.
- **Animations**: one KWin effect, so menus and windows all move the same way.

| Login screen | Lock screen |
| --- | --- |
| ![Login screen](docs/images/login.jpg) | ![Lock screen](docs/images/lock-screen.jpg) |

| Terminal | Icons |
| --- | --- |
| ![Terminal](docs/images/terminal.jpg) | ![Icons](docs/images/icons.jpg) |

| System Settings |
| --- |
| ![System Settings](docs/images/settings.jpg) |

## Installing

I built this for **Plasma 6.8 on Fedora 44, Wayland, 1920×1080**. It may work elsewhere, but
that's the only setup I've tested.

You'll need these fonts and tools:

```bash
sudo dnf install rsms-inter-fonts jetbrains-mono-fonts catharsis-cormorant-garamond-fonts python3-fonttools plasma-union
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

### The login screen

This one belongs to the whole system, so it's separate and asks for your password:

```bash
./login.sh
```

It installs SDDM if you don't have it, adds the theme and makes it the login screen from the next
boot on. Your open session isn't touched. Changed your mind? `./login.sh undo` brings back the one
you had.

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

If it's the login screen that won't let you in, your old one opens by itself when SDDM can't
start. For anything else, Ctrl+Alt+F3, log in and run

```bash
sudo gratiaplena-undo-login
sudo reboot
```

## Poking around

| Folder | What it has |
| --- | --- |
| `paleta.json` | every color, in one place |
| `gerar.py`, `gratia/` | the Python code that builds the theme and installs it |
| `tema/` | the QML, JavaScript, shader and finished images |
| `arte/` | the programs that made the images, in C and Python |
| `testes/` | the tests, and there are quite a few |
| `docs/` | the pictures on this page |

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
- The Bible pages were drawn with **Manufacturing Consent** (SIL Open Font License).
- The Gospel verses come from the **Douay-Rheims**, **Reina-Valera 1909**, **Crampon**, **Menge**,
  the Russian **Synodal** and the **Clementine Vulgate**, all in the public domain, and from **Bíblia Livre** (CC BY 3.0),
  by way of [bible_databases](https://github.com/scrollmapper/bible_databases), with
  the notes and loose quotes taken out.
- The wallpaper photo was enlarged with the **Real-ESRGAN** model.
- App logos belong to their owners. I only redrew them in blue.
- I found the photos used for the wallpaper and the lock screen online and don't own them. If
  one of them is yours, tell me and I'll credit you or take it down.

## License

The code is [MIT](LICENSE): download it, use it, change it, share it. The two photos and the
app logos aren't mine to license, so they're not covered by it.
