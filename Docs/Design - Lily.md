# Project Lily: design (organized, with comments)

Source: the original design text (kept privately, unchanged). This file restructures it without dropping anything. Plain text is the author's content; blockquotes marked **Comment** are mine. Engine question: `Design - Engine options.md`.

## 0. Decisions so far (2026-12-01)
- **Engine:** Godot 4 with C#, behind a platform interface; Qt is the fallback if the spike fails.
- **Mode:** vibe-coded, low effort but quality. Public on GitHub (General tier).
- **Start with rules-based behavior**, add a **local lightweight LLM** later (chat input, suggestions).
- **No-go list:** she stays out of system files and anything sensitive or unnecessary; focus on fun and quirky.
- **Contract screen:** one required quirky clause must be signed; serious clauses (senses, learning, mischief level, optional content) are optional, and she comments on them depending on what the user chooses and does.
- **Antivirus helper:** she can proactively reassure the user she only runs locally. See 5.4.
- **Lyrics:** only from the user's own local files.
- **NSFW capability: opt-in, off by default, public repo anyway.** A contract clause explains it, with a warning and an 18+ confirmation. All NSFW implementation and docs sit in their own module and folder, separate from the default path. Limit: GitHub forbids pornographic content, so the repo contains the toggle, gate and suggestive/flirty non-explicit content only; anything explicit would be user-supplied local packs, gitignored.

## 1. Pitch
Lily is a lightweight desktop companion for Windows and Linux. She starts with the computer and runs until the user turns her off.

> **Comment:** "Lightweight" and "starts with the computer" are the two strongest requirements. They rule out anything that idles heavily (see engine file). Needs a visible tray icon with Quit/Pause, and a "turn her off" that really stops her (and the autostart entry) rather than only hiding her.

## 2. Character
- Kobold with red scales, tan belly and palms, bright emerald eyes, white freckles on the cheeks, medium-long tail.
- Based on the red kobold of the author's earlier game, but as a sprite, and with red horns built into the head shape instead of the black horns.
- Personality: sarcastic, fun, "mostly" helpful, when she feels like it. Loves gnashing on gemstones. Curious about what you do.

> **Comment:** Sprite form means the art is the biggest cost (see section 9). The animation list below is the real scope driver: every behavior needs its own animation, likely in two facing directions. Decide the art style and sprite resolution early (pixel art vs. smooth 2D); it fixes the whole pipeline. Reusing the earlier game's character design needs a decision on who authors Lily's art.

## 3. Lifecycle
### 3.1 Running
- Starts with the computer unless the user turns her off.
- Rests in a crystal until awoken; when "asleep" she phases back into it. Crystal color follows the average desktop background color.

### 3.2 First run (intro)
1. A crystal manifests out of a portal onto the desktop.
2. The user clicks it a couple of times and she appears.
3. She greets, asks if she may hang around, assures the owner she will try to behave, and lists some of the things she can do.
4. Interrupting the intro: she gets miffed; if you keep poking, she steals your cursor or drags herself around.
5. Closing her early: disappointed; second time, miffed again.
6. After the intro: a kobold companion contract with silly legal wording. The user draws a signature with the mouse; it is saved inside her program.

> **Comment:** This is a small branching state machine with persistent counters (interruptions, early closes). Define it as data (steps, conditions, lines) so it can be tuned without code. The contract is a good place for a consent screen: list which senses she may use (window titles, Steam, Claude Code projects, typing patterns) as "clauses", each with its own tick box. That keeps the humor and also gives real consent for the privacy-sensitive features in section 5.
> "Saved inside her program": store it in her user data folder, not next to the executable.

## 4. Presence and movement
- Wanders around the desktop, jumps onto windows, hangs out.
- Falls off when the window she sits on is minimized or closed.
- Jumps between monitors when walking across the desktop.
- Mining animation (occasionally) while Minecraft is running, showing off findings.

> **Comment:** "Standing on windows" needs a live model of other windows: their rectangles, z-order (a covered edge is not a platform), minimized/closed state, and per-monitor DPI. Windows can report these as events (move, minimize, destroy), so no polling is needed. Elevated (admin) windows cannot be moved by a normal process, and exclusive-fullscreen games hide any overlay. She should detect fullscreen apps and sleep.
> On Linux this works on X11 only. Wayland does not give clients other windows' positions or an always-on-top overlay (compositor-specific exceptions exist). Realistic target: Windows first, Linux X11 second, Wayland as best effort or "crystal-only" mode.

## 5. Awareness (what she senses)
| Sense | Source | Windows | Linux X11 | Comment |
|---|---|---|---|---|
| Desktop, windows, active program | window list + titles + process names | easy | easy | Titles can contain private data; see 5.1 |
| Claude Code projects | `~/.claude` project folders, process list | easy | easy | Names and recency are cheap. Reading transcripts is private and would feed an LLM |
| ChatGPT projects | window/tab title only | partial | partial | There is no local data to read; a browser title is all she gets |
| Steam and games | Steam registry key and process, `appmanifest` files for names | easy | partial | Verify the exact key in the spike |
| Minecraft | process (`javaw`) and window title | easy | easy | |
| Other desktop companions | enumerate their (topmost, transparent) windows; track rectangles | doable | doable | See 5.2 |
| Weather | free keyless service (e.g. Open-Meteo) plus coarse location | easy | easy | Needs a location: ask once in the contract |
| Time of day, active hours | local clock, usage log | easy | easy | Event-driven (timers), no polling |
| Wallpaper color | wallpaper file path; recompute on settings-change event | easy | varies by desktop | Slideshow/Spotlight wallpapers need extra paths |
| Music | local music folder (configurable, not a fixed path hard-coded) | easy | easy | See 5.3 |

### 5.1 Privacy filter (needed, not in the original)
- A block list of apps/titles she never comments on (password managers, banking, adult-themed projects, private chats).
- She hides or sleeps during screen sharing, streaming, recording and presentations.
- Everything she learns stays on disk locally, with a "forget everything" button.

> **Comment:** The user works on Adult-themed projects too. A companion that comments on window titles, possibly on stream or in screenshots, would leak them without a filter. Treat this as a core feature.

### 5.4 Antivirus reassurance
She can say, in character, that she runs only on this computer, sends nothing out except what the user enabled (weather lookup, optional model download), and where her data lives.
> **Comment:** Words alone prove nothing, so back them with facts she can show: an "ask Lily what she can see" panel listing every sense that is on, the network calls she has made (probably just weather), and a "forget everything" button. I would not have her claim to be an antivirus or scan files. "Antivirus help" in the sense of explaining her own hooks and why a scanner may flag her is fine and useful. Real reassurance also needs a signed build later, open source on GitHub, and no secret network traffic.

### 5.2 Other companions
Detect their windows and react to their position and approach. "What they do" is realistically limited to movement and size changes, plus a table of known companions by process name. Mark as a stretch goal.

### 5.3 Music and lyrics
"Might hum lyrics from your music folder, or lyrics provided with her programming."
> **Comment:** Lyrics bundled with the program are copyrighted. If Lily is ever published, ship none; read lyrics tags or `.lrc` files from the user's own library only, or hum "la-la" with note symbols and the song title.

## 6. Interaction
- Chat with her. Adjust her behavior by chatting.
- Thoughtful suggestions on Claude Code / ChatGPT projects.
- Interesting gemstone facts.
- Comments on trigger words, phrases and built-in references.
- Comments on the weather and time of day.

> **Comment:** "Adjust behavior by chatting" works best if the chat layer maps requests to a defined settings schema (frequency of tricks, quiet hours, banned topics) rather than changing code. That also makes it testable. Gemstone facts and reference comments should be data files (JSON/resources) so more can be added without changing code; I can verify the gemstone facts when writing them.
> The chat and suggestions need a language model. Options: Anthropic API key (cost), local model (heavier, offline), or calling the `claude` CLI non-interactively (uses the existing plan; check its terms before relying on it). Without a model she can still run on rules plus the comment tables. Decide this early; it shapes the "personality" work.

## 7. Learning about the user
- Gets a feel for what the user is up to and for their personality; picks up on how they type to her and in other programs; learns active hours and schedule.

> **Comment:** Typing in other programs needs a global keyboard hook. That looks like a keylogger to antivirus and to users. Suggested limit: inside her own chat, store style summaries; outside, only timing/cadence (never content), and only with the contract tick box. A signed build and no hooks by default reduce false positives.

## 8. Mischief
- Plays tricks.
- Hangs onto the mouse until shaken off.
- Grabs the cursor or kicks windows aside when neglected too long.

> **Comment:** Moving the user's windows and cursor is the line between charming and disruptive. Guard rails: hard off-switch (hotkey and tray), a "mischief level" setting (default low), never during fullscreen/games/calls, never touching windows she did not walk on, and always restore a kicked window within a short time. All per-feature, all data-driven.

## 9. Production scope (what must be made)
- Sprite animations: idle, walk, jump, fall, sit on window edge, sleep/crystal phase in/out, mining, gnashing a gem, humming, cursor hang, kick, miffed, disappointed, talking, intro portal/crystal. Roughly 20 to 30 clips, mirrored.
- UI: speech bubbles, chat box, contract + signature pad, tray menu, settings.
- Data: comment tables, gemstone facts, reactions per game, intro script.
- Code: platform layer, perception, behavior, personality/LLM, persistence.

## 10. Risks, ranked (it's a red dot, so we attack these first)
1. A transparent, always-on-top, click-through window with a living sprite, on Windows (then X11). The idea dies here if it fails.
2. Window awareness (walk/fall/jump, multi-monitor, mixed DPI).
3. Idle cost: she must be close to 0% CPU/GPU while resting.
4. Art volume and consistency.
5. Antivirus and trust (hooks, window moving, autostart).
6. LLM cost and privacy.
7. Wayland.

## 11. Open questions
Answered: mode (vibe-coded), hosting (public GitHub), engine (Godot), brain (rules first, local LLM later), contract tick boxes (yes).

1. **Art:** pixel art or smooth sprites? I'd generate them through the ComfyUI/Krita pipeline, based on the red kobold references.
2. **Linux:** X11-only acceptable?
3. **Local LLM (later):** OK to pick a small model (roughly 1B parameters) and download it on first opt-in?
