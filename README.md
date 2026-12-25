# GTA: Vice City Crystal Edition

Crystal Edition is a patch for the original Xbox version of *Grand Theft Auto: Vice City*. It keeps the game you remember and improves how it looks, moves and controls, with native 720p, 60 FPS, a modern camera and an in-game settings menu.

<p align="center"><img src="docs/images/hero.svg" alt="Crystal Edition" width="100%"></p>

> [!NOTE]
> Crystal Edition is still in development. The current build is **P103**.

## Features
This patch adds the following to the game:
- Native 720p, with the HUD, menus and effects laid out to match. 480p still works.
- A 60 FPS option that leaves game speed alone.
- A modern right-stick camera, with an experimental over-the-shoulder view.
- A redrawn HUD: radar, crosshair, weapon box, health, armour and wanted stars.
- Even cutscene bars for your aspect ratio and boxed, readable subtitles.
- Sliders for field of view, render distance, pedestrian density and traffic density.
- The stock Trails effect split into Rich Lighting, Colour Boost and Motion Blur.
- An in-game cheat menu for vehicles, skins, weather and more.
- Full controller remapping and a fix for sticks that can't reach a full diagonal.
- Mod Hub, for switching between mod packs.
- Extra streaming memory on consoles with 128MB of RAM.
- Saves that move between version 1.0 and 1.1.

Every setting is in the **Crystal Config** menu, and can also be edited in `E:\TDATA\5454000F\CrystalHD.ini`. The [full manual](CRYSTAL-EDITION.md) covers each one.

<p align="center"><img src="docs/images/panorama.svg" alt="Vice City panorama" width="100%"></p>

#### HD Resolution
The stock game renders at 640x480. Crystal adds true 720p, chosen automatically when your console allows it, along with a calibration screen to line the HUD up with your TV. Optional anti-aliasing smooths edges at 720p for some frame rate.

<p align="center"><img src="docs/images/hd.svg" alt="Stock 480p and Crystal 720p" width="100%"></p>

#### Crystal HUD
New art for the radar ring and north marker, player arrow, crosshair, weapon and help boxes, digits, heart, armour and stars. Scopes are untouched, and a mod pack with its own HUD keeps it.

<p align="center"><img src="docs/images/hud.svg" alt="Stock and Crystal HUD" width="100%"></p>

#### Camera and Controls
Orbit freely with the right stick, set how fast it turns and how closely it follows, and widen the view up to 90. The over-the-shoulder aiming view is experimental and off by default. Any button on foot, in a vehicle or in an aircraft can be remapped.

<p align="center"><img src="docs/images/camera.svg" alt="Modern camera" width="100%"></p>

#### A Busier, Deeper City
Push render distance to 180%, pedestrians to 200% and traffic to 150%. All three start at the stock values.

<p align="center"><img src="docs/images/world.svg" alt="Render distance comparison" width="100%"></p>

#### Cutscenes
Keep the original bars, use even bars sized for your screen, or turn them off. Subtitles get a translucent backing and sit low, inside the bar when there is one.

<p align="center"><img src="docs/images/cutscene.svg" alt="Cutscene bars and subtitles" width="100%"></p>

#### Cheat Menu
Turn it on in Crystal Config, then click both sticks in game. The action slows while you browse. It is off by default.

<p align="center"><img src="docs/images/cheats.svg" alt="Cheat menu" width="100%"></p>

#### Crystal Config
One tabbed menu, reached from the pause menu's Display page.

<p align="center"><img src="docs/images/menu.svg" alt="Crystal Config" width="100%"></p>

#### Mod Hub
Put each pack in its own folder under `modpacks`, pick it in Mod Hub and restart. Packs keep their own saves. No packs are included.

<p align="center"><img src="docs/images/modhub.svg" alt="Mod Hub" width="100%"></p>

## Compatibility
There is a patch for every release below. Pick the one whose CRC32 matches your `default.xbe`.

| Release | Title ID | `default.xbe` CRC32 | Patch |
|---|---|---|---|
| USA 1.0 | `5454000F` | `83A9CDC8` | [1.0](patches/Vice%20City%20Crystal%20Edition%201.0.JMP) |
| USA 1.1 | `54540073` | `72FFA66D` | [1.1](patches/Vice%20City%20Crystal%20Edition%201.1.JMP) |
| PAL v3 | `5454000F` | `309C56DE` | [PAL v3](patches/Vice%20City%20Crystal%20Edition%20PAL%20v3.JMP) |
| PAL v4 | `5454000F` | `0D4A03E4` | [PAL v4](patches/Vice%20City%20Crystal%20Edition%20PAL%20v4.JMP) |
| PAL v5 | `5454000F` | `65C09A95` | [PAL v5](patches/Vice%20City%20Crystal%20Edition%20PAL%20v5%205454000F.JMP) |
| PAL v5 | `54540073` | `5ACBD11C` | [PAL v5](patches/Vice%20City%20Crystal%20Edition%20PAL%20v5%2054540073.JMP) |
| PAL v7 | `54540073` | `11ECC6CE` | [PAL v7](patches/Vice%20City%20Crystal%20Edition%20PAL%20v7.JMP) |
| JPN v2 | `54540073` | `4D66BBDE` | [JPN v2](patches/Vice%20City%20Crystal%20Edition%20JPN%20v2.JMP) |

USA 1.0 is the version Crystal is developed and tried on. The others are ports that have been checked in emulation only, so reports are welcome.

Crystal Edition does not work on the Xbox 360, whose emulator applies its own patches and crashes the game.

## Hardware Requirements
- A soft or hard modded original Xbox. No hardware mods are required.
- For 720p: a component or HD cable or adapter, with 720p enabled on the console. PAL consoles don't offer HD modes from the stock dashboard.
- A 128MB RAM upgrade is optional. It is used when present and needs a BIOS that supports it.

## Known Issues/Limitations
- Ports other than USA 1.0 have not been run on a console.
- Crystal's own menus are in English on every release.
- Save compatibility between releases is checked for USA 1.0 and 1.1. PAL and Japanese saves are untested.
- The stock controller diagram still shows the preset layout after remapping.
- The helicopter gun camera can jitter.
- Not every mod pack works, and a pack's own `default.xbe` is ignored.

## Installation
> [!IMPORTANT]
> Back up `E:\UDATA` for your game (`5454000F` and `54540073`) and `E:\TDATA\5454000F` first.

1. Copy your game's `default.xbe` somewhere safe.
2. Open [Jay's Magic Patcher](https://jayxbox.com) and load that unpatched `default.xbe`.
3. Apply the patch for your release from the table above.
4. Put the patched `default.xbe` back in the game folder and start the game.

`CrystalHD.ini` is created on the first run, with 60 FPS and the modern camera on. To go back, restore your original `default.xbe`.

Running from a disc image? Patch the XBE before building the image, and add the `modpacks` folder to it yourself.

## FAQ
**Q**: Which patch do I need? \
**A**: Check the CRC32 of your `default.xbe` against the table. A patch made for one release will not fit another.

**Q**: Do my old saves still work? \
**A**: Saves stay in the game's own format, so the stock game can still read them. On the Load and Save screens, **White** switches between the `5454000F` and `54540073` lists, and each save shows its version.

**Q**: Where are the settings kept? \
**A**: In `E:\TDATA\5454000F\CrystalHD.ini` on every release. Delete it to get the defaults back.

**Q**: Do I need other files or tools on the console? \
**A**: No. It is one `default.xbe` with your own game files.

**Q**: Does it work on the Xbox 360? \
**A**: No.

## Credits
By **Jay** (KAINOS, [jayxbox.com](https://jayxbox.com)), built with help from **Claude**. Thanks to the reVC team, grimdoomer and the others listed in the [full credits](CRYSTAL-EDITION.md#credits-and-resources).

---

<sub>An unofficial fan project, not affiliated with or endorsed by Rockstar Games, Take-Two Interactive or Microsoft. You need your own copy of the game.</sub>
