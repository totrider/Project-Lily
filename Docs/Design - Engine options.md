# Project Lily: engine options

Written from general knowledge, not fresh research. Version-specific behavior (Unity 6 transparency, Godot 4.x passthrough) should be proven in the spike below before anything is built on it.

## What the engine must do
- Borderless, per-pixel transparent, always-on-top window; clicks pass through everywhere except on Lily.
- Near-zero CPU/GPU and modest RAM while she rests; small download.
- Call OS APIs: window list and events, move other windows, set cursor, tray icon, autostart, wallpaper.
- 2D sprite animation, speech bubbles, a text chat box, a signature pad.
- Windows first, Linux (X11) later.
- Workable for me to build and verify without clicking through an editor (text-based project files, CLI runs).

## Candidates
| | Transparent + click-through | Idle weight | Linux | Build/test by me | Verdict |
|---|---|---|---|---|---|
| **Unity 6** | Windows only, via native hacks (DWM frame extension, layered window, per-frame hit test to toggle click-through); fragile across graphics settings. Linux transparent player is not supported | Heavy runtime, large build; continuous render unless throttled | Poor | Scenes/animators are editor-authored; the rule "author setup by hand once" would put the author in the editor for a project I'm meant to build alone | Works on Windows, but fights the whole brief |
| **Godot 4** | Built in: per-pixel transparency, borderless, always-on-top, and a mouse-passthrough polygon you can update when she moves (event-driven, no polling) | Light (tens of MB RAM idle, small export); can idle at very low FPS | X11 good; Wayland limited like everyone | Scenes/resources are plain text; headless CLI, scripted exports, viewport screenshots | **Recommended to prove first** |
| **Qt (PySide6 or C++)** | Mature translucent frameless windows and shaped masks | Moderate (Python adds weight) | Best X11 maturity | Plain code, fast iteration | Best fallback; less game-like animation |
| **.NET + Avalonia/Skia** | Transparent topmost windows on Windows and X11 | Moderate | Fair | Plain C# | Reasonable; I would write the animation/state layer myself |
| **Tauri / Electron** | Transparent windows work; click-through exists | Electron heavy; Tauri light but Linux WebKit transparency is flaky | Mixed | Plain web code, easy UI | Good for UI, weaker as a sprite overlay |
| **Rust (winit + wgpu/Bevy)** | Works, full control | Lightest | Good X11 | Plain code, but I'd build text/UI rendering myself | Best final footprint, most work; keep as a later option |

## Recommendation
**Godot 4 as the presentation layer, with a thin platform layer behind an interface** (`desktop sensors/actuators`: window list and events, cursor, tray, autostart, wallpaper). Windows implementation first; an X11 implementation later; nothing else in the project touches the OS directly.

- Why not Unity: the Windows overlay works only through native tricks, Linux transparency isn't supported, it is heavy for an always-on-run app, and its editor-bound setup is the opposite of "Claude builds it alone". The one thing Unity offers is familiarity and an earlier project's tooling; those are mostly 3D/Blender pipeline, which a 2D sprite project doesn't use.
- Why Godot: the overlay features are first-class instead of hacks; everything is text, so I can write, run, test and export from the command line; UI nodes cover bubbles, chat box and signature pad.
- Language inside Godot: **C# (Godot .NET)** keeps the same language and conventions as the author's other C# work and makes Win32 calls simple (P/Invoke). GDScript is lighter to ship but needs a native extension for OS calls. Proposed default: C#.
- **Open point:** if "no Godot, ever" is a hard preference, the next choice is Qt, not Unity. (Resolved: Godot was chosen.)

## The spike (do this before committing to anything)
Build the smallest throwaway in Godot: a transparent window with a placeholder sprite that (1) is clickable only on the sprite, (2) stands on the top edge of the foreground window, (3) falls when that window is minimized or closed, (4) idles near 0% CPU. Measure idle RAM/CPU and the exported size. If it fails, repeat the same four checks in Qt. This is the only part that is meaningfully testable before real art exists, and it answers the main risk.
