# Grand Theft Auto: Vice City - `Crystal Edition`

Grand Theft Auto: Vice City - `Crystal Edition` is a patch for the original Xbox version of *Grand Theft Auto: Vice City*. It keeps the game you remember and improves how it looks, moves and controls, with forced 720p, 60 FPS, a modern camera and an in-game settings menu.

<p align="center"><img src="docs/images/hero.png" alt="GTA: Vice City Crystal Edition" width="100%"></p>

> [!NOTE]
> Crystal Edition is still being tested. The current release is **1.10**.

## Features
This patch adds the following to the game:
- Forced 720p (Optional), with the HUD, menus and screen effects all catering to the larger resolution.
- 60 FPS that doesn't break animations/physics/timers.
- A modern right-stick camera and aiming, with sensitivity, acceleration and smoothing configurations available (and an experimental over-the-shoulder 3rd-person view).
- A redrawn HUD: radar, crosshair, weapon box, health, armour and wanted stars.
- Evened cutscene bars for your aspect ratio and boxed, readable subtitles.
- Sliders for field of view, render distance, pedestrian density and traffic density.
- The stock "Trails" effect split into Rich Lighting, Colour Boost and Motion Blur.
- An in-game cheat menu overlay for all built in cheat codes plus extras. Button combos still work.
- Full controller remapping and a fix for modern analog sticks that can't reach a full diagonal (walking diagonally).
- Mod Hub, for switching between mod packs.
- Extra streaming memory on consoles with 128MB of RAM.
- Universal save game system that moves between the `5454000F` and `54540073` releases without corruption.
- Many various QoL fixes for bugs that don't harm the authentic vanilla core gameplay.

> Every setting is in the **Crystal Config** menu, and can also be edited in `E:\TDATA\5454000F\CrystalHD.ini`.

#### HD Resolution
The stock game renders at 640x480. Crystal adds true 720p, chosen automatically when your console allows it, along with a calibration screen to line the  up with your TV, especially useful if you are running more modern aspect ratios. Optional anti-aliasing smooths edges at 720p at the cost of significant frame rate.

<p align="center"><img src="docs/images/graphics.png" alt="Graphics tab" width="100%"></p>

#### Crystal HUD
New art for the radar ring and north marker, player arrow, crosshair, weapon and help boxes, digits, heart, armour and stars. Scopes are untouched, and a mod pack with its own HUD keeps it.

<p align="center"><img src="docs/images/hud.png" alt="Illustration of the Crystal HUD" width="100%"></p>
<p align="center"><sub>Illustration, not a screenshot.</sub></p>

New frame textures for equipped items/weapons to freshen things up a bit.
In-game models were used as loose references where possible.

<p align="center"><img src="docs/images/tools.jpg" alt="3D wireframe models from source files" width="100%"></p>
<p align="center"><img src="docs/images/new tools compared.png" alt="Nice!" width="100%"></p>

> These textures are embedded inside the patched xbe (atlas textures).
Modpacks that use custom frames will override these by default. If a modpack does not contain override textures, they will default to this.

#### Camera and Controls
Orbit freely with the right stick, set how fast it turns and how closely it follows, and widen the view up to 90. Pull back on foot and you keep running towards the camera while it swings round behind you. The over-the-shoulder aiming view is experimental and off by default. Any button on foot, in a vehicle or in an aircraft can be remapped.

<p align="center"><img src="docs/images/camera.png" alt="Camera tab" width="100%"></p>

To remap, open the **Controls** tab, pick On Foot, Vehicle or Aircraft, press **A** on an action and then the new button. If another action in that list already uses it, the two swap. **Reset to Default** restores all three lists. Sticks and Start can't be reassigned.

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

In the ini these live under `[Controls]`. Use `Default`, `A`, `B`, `X`, `Y`, `Black`, `White`, `LT`, `RT`, `Up`, `Down`, `Left`, `Right`, `LS`, `RS` or `Back`.

</details>

#### A Busier, Deeper City
Push render distance, pedestrian density and traffic density to 200%. All three start at the stock values. 
> While currently unobserved, increasing/decreasing these values to 200% and/or 0% could cause unexpected behaviour. Render distance can't be reduced below 100% due to observed issues. 

<p align="center"><img src="docs/images/world.png" alt="World tab" width="100%"></p>

#### Cutscenes
Keep original uneven bars, or corrected and sized for your screen, or turn them off entirely. 
Subtitles get a translucent backing with subtitles turned off, and sit inside the cutscene bars when they're turned on.

#### Cheat Menu
Turn it on in Crystal Config, then click both sticks in game. The game speed slows, and audio gets a low-pass filter while you browse. It is off by default.

<p align="center"><img src="docs/images/cheats.png" alt="Cheat menu lists" width="100%"></p>

#### Crystal Config
One tabbed menu, reached from the pause menu's Display page.

<p align="center"><img src="docs/images/menu.png" alt="Crystal Config" width="100%"></p>
<p align="center"><sub>Menu images are rendered from the build's own drawing code, not captured on a console.</sub></p>

**Up / Down** moves, **Left / Right** changes a value, **A** selects, **LT / RT** switches tab and **B** goes back. Options marked **\*** apply after a restart. **Mod Hub** and **Restart Game** are at the bottom of every tab but Controls.

<details>
<summary><b>Every setting and its default</b></summary>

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

</details>

#### Mod Hub
Switch between mod packs from inside the game. No packs are included.

1. Make a `modpacks` folder next to `default.xbe`. On an original Xbox hard drive, **Mod Hub** can make it for you.
2. Give each pack its own folder, with files at the same paths as in the game. Use plain names.
3. Open **Mod Hub**, pick a pack and press **A**.
4. Choose **Restart Game**.

- A pack lasts for one session. **Restart Game** keeps it loaded; after powering off or returning to the dashboard, you're back in Vanilla.
- Any file in the pack replaces the game file at the same path, and new files load too.
- Ship `.img` and `.dir` archives as matched pairs.
- Each pack keeps its own saves, under `E:\UDATA\5454000F\CrystalMods\`. Vanilla keeps your normal saves.
- A pack's own `default.xbe` is ignored, so changes made only inside it are not carried over.
- Only use packs you trust, with Xbox-compatible scripts.

<p align="center"><img src="docs/images/modhub.png" alt="Mod Hub" width="100%"></p>

## Compatibility
There is a patch for each NTSC release. Pick the one whose CRC32 matches your `default.xbe`.

| Release | Title ID | `default.xbe` CRC32 | Patch |
|---|---|---|---|
| NTSC | `5454000F` | `83A9CDC8` | [Patch](patches/Grand%20Theft%20Auto%20-%20Vice%20City%205454000F%20%7B720p%7D%20%28NTSC%29%20%5BJay%5D.JMP) |
| NTSC | `54540073` | `72FFA66D` | [Patch](patches/Grand%20Theft%20Auto%20-%20Vice%20City%2054540073%20%7B720p%7D%20%28NTSC%29%20%5BJay%5D.JMP) |

`5454000F` is the version Crystal is developed and tried on. The `54540073` port has been checked in emulation only, so reports are welcome. PAL and Japanese releases are not supported.

## Hardware Requirements
- A soft or hard modded original Xbox. No hardware mods are required.
- A complete, good copy of the game. Crystal reads your game files directly and does not use `GTA_VC.CAP.Final` or the Z: cache.
- For 720p: a component or HD cable or adapter, with 720p enabled on the console.
- A 128MB RAM upgrade is optional. It is used when present and needs a BIOS that supports it.

## Known Issues/Limitations
- The stock controller diagram still shows the preset layout after remapping.
- Not every mod pack works, and a pack's own `default.xbe` is ignored. Modpacks have been noted to have problems that are not caused by this patch.
- Calibration screen is still not 1:1 with actual in-game HUD. Some representations are either the wrong font and colour, or they don't match the exact positions. The item highlighter also needs work.
- Having Anti-aliasing enabled during fog effects, (e.g Malibu club, pole position club), absolutely tanks FPS.
- Crystal Edition does not work on the Xbox 360. The reason is currently unknown. Emulation is also to be considered unsupported.

## Installation
> [!IMPORTANT]
> Back up `E:\UDATA` for your game (`5454000F` and `54540073`) and `E:\TDATA\5454000F` first.

1. Copy your game's `default.xbe` to somewhere on your PC.
2. Open [Jay's Magic Patcher](https://www.jayxbox.com/Retail-Game-Modification/Magic-Patcher.php) or [Patch Hub](https://www.jayxbox.com/Retail-Game-Modification/PatchHub.php) and load your Vice City Crystal Edition patch and your unpatched `default.xbe`.
3. Apply the patch for your release from the table above. The patcher will tell you if the CRC32 check matches. If it doesn't, double check your xbe version & title ID [here](https://www.jayxbox.com/Misc/XBE-Analyzer.php).
4. Put the new `patched.xbe` in the game folder and launch it via your dashboard's file explorer. 
> `No need to replace the original 'default.xbe' or delete 'GTA_VC.CAP.Final', they can be left alone.`

`CrystalHD.ini` is created on the first run, with 60 FPS and the modern camera on. To remove, simply launch your original `default.xbe` instead, delete the patched.xbe. Leave your TDATA\ alone, the loose created crystal files/folders won't affect regular gameplay.

Running from a disc image? Patch the XBE before building the image, and create and populate the `modpacks` folder if you wish to use those.

## Troubleshooting
| Problem | Try |
|---|---|
| Dirty disc error | Check your game files are complete and undamaged. `E:\TDATA\5454000F\CrystalDisc.txt` records some fatal errors and may name the file. It is not cleared by a good start |
| Game only ran with `GTA_VC.CAP.Final` on stock | Some loose files are probably bad. Recopy the game |
| Stuck on 480p | Check the cable and dashboard video settings, and that Resolution is Auto 720p |
| Settings act strangely | Delete `CrystalHD.ini` and start again |
| Mod pack misbehaves | Switch to Vanilla. If that is fine, the problem is in the pack |
| Can't create the `modpacks` folder | Disc images are read only: add the folder to the image |

## FAQ
**Q**: Which patch do I need? \
**A**: Check the title ID of your `default.xbe` with https://jayxbox.com/Misc/XBE-Analyzer.php against the table.

**Q**: Do my old saves still work? \
**A**: Saves stay in the game's own format, so the stock game can still read them. On the Load and Save screens, **White** switches between the `5454000F` and `54540073` lists, and each save shows its version.

**Q**: Where are the settings kept? \
**A**: In `E:\TDATA\5454000F\CrystalHD.ini` on both releases, with a comment above each one. It also holds the HUD layout for each video mode. The game only writes to it when you change something in Crystal Config. Delete it to get the defaults back. Brightness and subtitles are kept in the game's own preferences.

**Q**: Do I need other files or tools on the console? \
**A**: No. It is one `default.xbe` with your own game files.

**Q**: Does it work on the Xbox 360? \
**A**: No.

## Credits
**Jay** ([jayxbox.com](https://jayxbox.com)): project, design, direction and hardware testing.

AI was used to build much of the injected code for the patch under strict guidance. I take pride only in the parts that count. It's important that is made clear as I know there are those who are not comfortable with use of generative assistance, and deception is never my intention. Please do not use Crystal Edition if this is not something you support, but please know that I do these things for the community and never for profit.

### The game
*Grand Theft Auto: Vice City* was developed by **Rockstar North** and published by **Rockstar Games**. The Xbox version was brought across by **Rockstar Vienna**.

### Research, reference and goats
| Resource | Used for |
|---|---|
| **Jao12345**'s 60 FPS patch | Reference patch for the frame rate change |
| **retroszur**'s HUD Fix patch | Reference patch for the ammo counter position |
| [Cxbx-Reloaded](https://github.com/Cxbx-Reloaded/Cxbx-Reloaded) | Xbox graphics and kernel definitions, and early testing |
| [XboxDev/xbedump](https://github.com/XboxDev/xbedump) | XBE file structure |
| [XboxImageXploder](https://github.com/grimdoomer/XboxImageXploder) (grimdoomer) | For pushing the letter and xploding sections to an XBE |
| [.lavenderStarlight+](https://github.com/faithvoid) | For collaboration on modern camera systems and immersive adjustments |
| thekiller95sd, SoLjA_RGH, Hellraiser988, [Wade.Retro.Revive](https://www.youtube.com/channel/UC5cZ6WKy6I1sqBrVbhhjbqg) | Most goated testers, y'all rock |
| [Xbox-scene](https://discord.gg/xbox-scene) | Best xbox community ever! |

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
