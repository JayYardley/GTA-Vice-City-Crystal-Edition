<p align="center"><img src="docs/crystal-edition/hero.png" alt="GTA: Vice City - Crystal Edition" width="100%"></p>

<p align="center">
<b><a href="#what-it-does">What it does</a></b> &nbsp;◆&nbsp;
<b><a href="#install">Install</a></b> &nbsp;◆&nbsp;
<b><a href="#using-it">Using it</a></b> &nbsp;◆&nbsp;
<b><a href="#controls">Controls</a></b> &nbsp;◆&nbsp;
<b><a href="#mod-packs">Mod packs</a></b> &nbsp;◆&nbsp;
<b><a href="#if-something-goes-wrong">Help</a></b> &nbsp;◆&nbsp;
<b><a href="#credits-and-resources">Credits</a></b>
</p>

**Crystal Edition** is a patched executable for *Grand Theft Auto: Vice City* on the original Xbox. It keeps the game you remember and improves how it looks, moves and controls. One `default.xbe`, your own game files.

> **In development.** The current build is **P103**. USA 1.0 is the version it is developed on; USA 1.1 is a port checked in emulation only. See the [readme](README.md#compatibility) for the patch for each release.

---

## What it does

<p align="center"><img src="docs/crystal-edition/features.png" alt="Feature overview" width="100%"></p>

### Picture
- **Native 720p**, with HUD, menus and effects laid out to match. 480p is still supported.
- **Screen Calibration** to line the HUD up with your TV.
- **Cutscene bars**: Original, Adaptive (even bars that suit your aspect ratio) or Off.
- **Readable subtitles**: a translucent backing box. In cutscenes they sit low on the screen, inside the bar when there is one.
- **Anti-aliasing** option for 720p, off by default.
- **Font fix** for the stray dot that appears before a capital **M** (a bug in the game's own font data).

### Speed and feel
- **60 FPS** option. Game speed stays the same.
- **Modern camera**: free right-stick orbit, adjustable speed and follow, no forced first-person look. Pull back on foot and you keep running towards the camera while it swings round behind you.
- **Field of view** from 70 (stock) to 90.
- **Deadzone Fix** so pads that can't reach a full diagonal still run.
- **Render distance, pedestrian density and traffic density** sliders.
- **Cheat menu** (off by default): click both sticks to spawn vehicles and run cheats, with the game slowed while it is open.

### Crystal HUD

<p align="center"><img src="docs/crystal-edition/hud.png" alt="Illustration of the Crystal HUD" width="100%"></p>
<p align="center"><sub>Illustration, not a screenshot. The radar ring, north marker, player arrow, crosshair, weapon rim, heart and stars are drawn from the Crystal art.</sub></p>

New radar ring with a crystal north marker, crosshair, player arrow, weapon box rim, help box rim, clean digits, cut-gem heart, armour and wanted stars. Sniper, laser and rocket scopes are unchanged. A mod pack with its own `hud.txd` or `fonts.txd` keeps its own look.

---

## Install

### You need
| | |
|---|---|
| Console | Original Xbox able to run homebrew |
| Game | A USA release listed in the [compatibility table](README.md#compatibility), with its matching patch |
| Files | A complete, good copy. Crystal reads your game files directly and does not use `GTA_VC.CAP.Final` or the Z: cache |
| For 720p | HD cable or adapter, with 720p enabled in the dashboard |

**Xbox 360 is not supported at present.** The game crashes there, and the reason is currently unknown.

### Steps

<p align="center"><img src="docs/crystal-edition/install.png" alt="Folder layout" width="85%"></p>

1. Back up `E:\UDATA\5454000F` and `E:\UDATA\54540073` (saves) and `E:\TDATA\5454000F` (settings).
2. In the game folder, rename `default.xbe` to `default.stock.xbe`.
3. Copy the Crystal XBE in and name it `default.xbe`.
4. Start the game. `CrystalHD.ini` is created on the first run, with **60 FPS** and the **Modern camera** on.

**Playing from a disc image?** Put the Crystal XBE in before you build the image. For mod packs, create the `modpacks` folder inside the image yourself.

**Going back:** delete Crystal's `default.xbe` and rename `default.stock.xbe` back.

---

## Using it

<p align="center"><img src="docs/crystal-edition/open-menu.png" alt="How to open Crystal Config" width="100%"></p>

| Button | In the menu |
|---|---|
| Up / Down | Move |
| Left / Right | Change the value |
| A | Select |
| LT / RT | Switch tab |
| B | Back |

Options marked **\*** apply after a restart. **Mod Hub** and **Restart Game** are at the bottom of every tab but Controls.

<table>
<tr>
<td width="50%"><img src="docs/crystal-edition/menu-display.png" alt="Display tab"></td>
<td width="50%"><img src="docs/crystal-edition/menu-camera.png" alt="Camera tab"></td>
</tr>
<tr>
<td><img src="docs/crystal-edition/menu-game.png" alt="Game tab"></td>
<td><img src="docs/crystal-edition/menu-controls.png" alt="Controls tab"></td>
</tr>
</table>
<p align="center"><sub>Menus rendered in a test harness from an earlier build, not captured on a console. The tabs have since been regrouped as below.</sub></p>

### Settings

| Tab | Setting | Choices | Starts as |
|---|---|---|---|
| Screen | Screen Calibration | opens the calibration screen |  |
| Screen | Resolution \* | Auto 720p, Auto SD | Auto 720p |
| Screen | Brightness | slider |  |
| Screen | HUD, Subtitles | Off, On | On |
| Screen | Radar | Off, Blips, Map+Blips | Map+Blips |
| Screen | Cutscene Bars | Off, Original, Adaptive | Adaptive |
| Graphics | Frame Rate \* | 30, 60 FPS | 60 FPS |
| Graphics | Anti-Aliasing \* | Off, On | Off |
| Graphics | Rich Lighting, Colour Boost, Motion Blur | Off, On | On |
| World | Render Distance | 100% to 180% | 100% |
| World | Ped Density | 50% to 200% | 100% |
| World | Traffic Density | 50% to 150% | 100% |
| World | Cheat Menu | Off, On | Off |
| Camera | Camera Mode | Vanilla, Modern | Modern |
| Camera | Shoulder Camera (experimental) | Off, On | Off |
| Camera | Camera Speed | 0.3x to 2.7x | 1.0x |
| Camera | Camera Follow | 1 (loose) to 10 (tight) | 6 |
| Camera | FOV | 70 to 90 | 70 |
| Controls | Deadzone Fix | Off, On | On |

### Saves
Saves stay in the game's own format. On the Load and Save screens, **White** switches between the `5454000F` and `54540073` lists, and each save shows its version and title ID. A mod pack keeps one list of its own.

### CrystalHD.ini

Crystal's settings can also be edited in `E:\TDATA\5454000F\CrystalHD.ini`, which has a comment above each one and also holds the HUD layout for each video mode. An excerpt:

```ini
[Crystal]
; Frame rate. 0 = 30 FPS (stock), 1 = 60 FPS.
Fps60=1
; 0 = Vanilla, 1 = Modern (free orbit camera).
ModernCamera=1
CameraFollow=06
Fov=70
```

The game only writes to this file when you change something in Crystal Config. Delete it to get Crystal's defaults back. Brightness and subtitles are kept in the game's own preferences, so they stay as they are.

---

## Controls

<p align="center"><img src="docs/crystal-edition/remap.png" alt="How to remap a button" width="100%"></p>

If another action in that list already uses the button, the two swap and the menu tells you. **Reset to Default** restores all three lists. Sticks and Start can't be reassigned.

<details>
<summary><b>Every remappable action, with its button on the Standard layout</b></summary>

| On Foot | Button |
|---|---|
| Fire / attack | RT |
| Aim / target, Answer phone | LT |
| Sprint, Sniper zoom out | A |
| Jump, Sniper zoom in | X |
| Enter / exit vehicle | Y |
| Crouch | Left stick click |
| Next / previous weapon | D-pad right / left |
| Pick up / Holster weapon | D-pad up / down |
| Change camera | White |
| Camera behind you | Black |
| Look behind | Right stick click |

| Vehicle | Button |
|---|---|
| Accelerate / Brake and reverse | RT / LT |
| Handbrake | B |
| Side mission | X |
| Radio station, Bike wheelie view | Black |
| Horn | Left stick click |
| Drive-by, Tank and firetruck fire | Right stick click |

| Aircraft | Button |
|---|---|
| Throttle up / down | RT / LT |
| Rockets | B |
| Side mission | X |
| Radio station | Black |
| Guns | Right stick click |

</details>

In the ini these live under `[Controls]`. Use `Default`, `A`, `B`, `X`, `Y`, `Black`, `White`, `LT`, `RT`, `Up`, `Down`, `Left`, `Right`, `LS`, `RS` or `Back`.

---

## Mod packs

<p align="center"><img src="docs/crystal-edition/modhub.png" alt="Mod pack folder layout" width="85%"></p>

<table>
<tr>
<td width="55%" valign="top">

1. Make a `modpacks` folder next to `default.xbe`. On an original Xbox hard drive, **Mod Hub** can make it for you.
2. Give each pack its own folder, with files at the same paths as in the game. Use plain names.
3. Open **Mod Hub**, pick a pack, press **A**.
4. Choose **Restart Game**.

A pack lasts for one session. **Restart Game** keeps it loaded; after powering off or returning to the dashboard, you're back in Vanilla.

</td>
<td><img src="docs/crystal-edition/menu-modhub.png" alt="Mod Hub"></td>
</tr>
</table>

- Any file in the pack replaces the game file at the same path, and new files load too.
- Ship `.img` and `.dir` archives as matched pairs.
- **Each pack keeps its own saves**, under `E:\UDATA\5454000F\CrystalMods\`. Vanilla keeps your normal saves.
- A pack's own `default.xbe` is ignored, so changes made only inside it are not carried over.
- Packs are not included. Only use ones you trust, and Xbox-compatible scripts only.

---

## If something goes wrong

| Problem | Try |
|---|---|
| Dirty disc error | Check your game files are complete and undamaged. `E:\TDATA\5454000F\CrystalDisc.txt` records some fatal errors and may name the file. It is not cleared by a good start |
| Game only ran with `GTA_VC.CAP.Final` on stock | Some loose files are probably bad. Recopy the game |
| Stuck on 480p | Check the cable and dashboard video settings, and that Resolution is Auto 720p |
| Settings act strangely | Delete `CrystalHD.ini` and start again |
| Mod pack misbehaves | Switch to Vanilla. If that is fine, the problem is in the pack |
| Can't create the `modpacks` folder | Disc images are read only: add the folder to the image |

---

## Credits and resources

### Crystal Edition
**Jay** ([jayxbox.com](https://jayxbox.com)): project, design, direction and hardware testing.

AI was used to build much of the injected code for the patch under strict guidance. I take pride only in the parts that count. It's important that is made clear as I know there are those who are not comfortable with use of generative assistance, and deception is never my intention. Please do not use Crystal Edition if this is not something you support, but please know that I do these things for the community and never for profit.

### The game
*Grand Theft Auto: Vice City* was developed by **Rockstar North** and published by **Rockstar Games**. The Xbox version was brought across by **Rockstar Vienna**.

### Research and reference
| Resource | Used for |
|---|---|
| [reVC](https://github.com/mrxenginner/reVC) (the re3 team, led by aap), and [AltronMaxX's copy](https://github.com/AltronMaxX/reVC) | Guide to how the game works. The Xbox release differs, so everything was checked against the retail XBE |
| **Jao12345**'s 60 FPS patch | Reference for the frame rate change |
| **retroszur**'s HUD Fix patch | Reference for the ammo counter position |
| **SoLjAh-RGH** | Thank you for keeping GTA alive on the original Xbox |
| [Cxbx-Reloaded](https://github.com/Cxbx-Reloaded/Cxbx-Reloaded) | Xbox graphics and kernel definitions, and early testing |
| [XboxDev/xbedump](https://github.com/XboxDev/xbedump) | XBE file structure |
| [XboxImageXploder](https://github.com/grimdoomer/XboxImageXploder) (grimdoomer) | For pushing the letter and xploding sections to an XBE |

### Mod packs tried with Mod Hub
| Pack | By |
|---|---|
| The Rad Mod | **JohnnyBaboon** (compilation) |
| SH Exotica Biohazard | **gunby** (the wraith), building on the Biohazard Exotica mod by its original author |
| Liberty City, Myriad Island, 10th Anniversary Edition | Their respective authors. If one is yours, get in touch to be named |

The packs belong to the people who made them and are not distributed with Crystal Edition. Not every pack works fully, and some packs were out of date when tested. I removed all files in the modpacks that didn't change compared to stock, and kept the folder hierarchy identical. Please do not ask me for these modpacks, they can be found online.

### Tools
[Python](https://www.python.org) · [GCC and binutils](https://gcc.gnu.org) · [Keystone](https://www.keystone-engine.org) · [Capstone](https://www.capstone-engine.org) · [Unicorn](https://www.unicorn-engine.org) · [NumPy](https://numpy.org) · [Pillow](https://python-pillow.org) · [OpenCV](https://opencv.org) · [cairo](https://www.cairographics.org) · [librsvg](https://wiki.gnome.org/Projects/LibRsvg) · Poppins typeface (illustrations)

---

<sub>An unofficial fan project, not affiliated with or endorsed by Rockstar Games, Take-Two Interactive or Microsoft. Grand Theft Auto and Vice City are trademarks of Take-Two Interactive. Xbox is a trademark of Microsoft. You need your own copy of the game.</sub>

<p align="center"><b>Original hardware. Original experience. Crystal clear.</b></p>
