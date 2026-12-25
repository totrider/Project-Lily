# Chat with Lily (design, agreed direction 2026-12-05)

Nothing built yet. This records what was agreed in conversation.

## Goal
Right-click her: a small prompt window opens (parchment style, like the contract) with an input line and a scrolling reply, for answers more substantial than the speech bubble. The bubble stays for one-liners. The window takes focus only because the user opened it.

## Shape
Two interfaces, each with interchangeable providers the user opts into. Everything works with the free built-in defaults; nothing outside is required.

**Brain (writes the reply)**
- Built-in tiny model (1-4B, 1-3 GB file, runs on CPU; embedded, e.g. LLamaSharp). The default. The model file is downloaded on opt-in, never in the repo.
- OpenAI-style endpoint with base URL + optional key: covers local servers (Ollama, LM Studio, llama.cpp, KoboldCpp) and paid services (OpenAI/ChatGPT API, Gemini, Mistral, OpenRouter).
- Claude: optional extension for more serious questions (headless Claude Code at a small model, or an API key). Check Anthropic's terms on an app driving a subscription login before shipping.

**Search (fetches facts; the brain sums them up in her voice)**
- Must have a free, keyless default that uses no AI tokens.
- Wikipedia API for history and general knowledge.
- Current news, candidates to verify in the try-out: RSS feeds (list as data, user-editable), GDELT news search (free, keyless), Wikipedia's current events.
- Optional: a search API with the user's own key; Claude's own web search when Claude is the brain.
- Rejected: scraping Google's results / AI answer (terms, bot checks, brittle).

**Hardware advisor**
Reads GPU, VRAM, RAM through `IDesktopSensor`, compares with a `models.json` table (size, needs, download link) and marks each model recommended / possible / too heavy.

## Rules
- Cost only while answering: no background work, no polling. Model unloads after some idle minutes.
- Persona as data (`persona.json`, voice examples from `remarks.json`, mischief level from the contract). A new contract clause is the opt-in.
- She knows about the screen only what the ticked clauses already allow.
- Keys live in the user data folder, never in the repo.
- Low priority, later: ComfyUI and other integrations, voice, long-term memory.

## Order
1. Try-out outside the game: 2-3 tiny models with a draft persona on CPU and GPU (speed, memory, voice), and a probe of the free search sources.
2. Prompt window, the two interfaces, a fake for the quiet test.
3. Built-in model.
4. Search.
5. Hardware advisor and model picker.
6. OpenAI-style and Claude providers.
7. Faces and actions driven by replies (reply = line + face + one whitelisted action).

## Try-out results (2026-12-05)
Files: a local scratch folder (llama.cpp build b13007 CPU + Vulkan, three models, `tryout.py`, `results/`).

| Model (Q4 file) | File | GPU (Vulkan) | CPU only | Memory | Verdict |
|---|---|---|---|---|---|
| Gemma 3 1B | 0.8 GB | ~200 tok/s | 13-19 tok/s | 1.5 GB RAM / 0.9 GB VRAM | too weak: wrong facts, cannot pick a source, repeats itself |
| Llama 3.2 3B | 2.0 GB | ~175 tok/s | ~8 tok/s | 3.9 GB RAM / 2.5 GB VRAM | follows facts, but drops character when pushed, refuses the news, rambling search queries |
| Gemma 3 4B | 2.5 GB | ~125 tok/s | ~6 tok/s | 4.6 GB RAM / 3.1 GB VRAM | best: stays in character, 8/8 on choosing none/wiki/news, 4/5 actions right, says "I don't know" when the facts lack the answer |

- On the GPU every answer is under a second. On this CPU a searched answer (choose source, then answer) takes 12-15 s. Model load 2-4 s.
- The Vulkan build is 37 MB and works on any GPU brand (the CUDA build is 700+ MB): use Vulkan with CPU as fallback.
- No model can do sums (17 x 23 gave 107, 23 and one right answer): arithmetic needs a small calculator in code.
- The forced JSON shape (reply + face + action, and the source chooser) worked on all three.
- Persona draft overdoes "shiny" and is cold when the user is down: needs tuning with more varied examples.
- Search: Wikipedia search + summary work; BBC's RSS feed works; Wikipedia's current events page works (as wikitext). GDELT answered "too many requests" on every try: not usable as a default. Google News RSS works but its terms allow personal feed readers only: not a shipped default.
- Unexplained: the server died twice in the very first two runs (no error in its log), then never again in seven runs. One more reason to run the model as a separate process.
- Licences: Gemma and Llama models each have their own terms; she links to the download, the user accepts them.

## Decisions after the try-out (2026-12-05)
- **The model runs as a hidden helper process** (llama.cpp's server), started when the prompt opens and stopped after some idle minutes. Not embedded. This replaces "embedded, e.g. LLamaSharp" above.
- The two silent server deaths in the try-out were the user's antivirus (Avast) quarantining the downloaded server program. So: a missing or blocked helper must be detected and explained in plain words (she says what happened and what to allow), never a silent failure. A real risk for other users too.
- **Where she thinks is a user setting**, default Auto, decided once per prompt (nothing polled):
  - Auto: graphics card when it has enough free memory for the model (about 3 GB for the 4B model, read through `IDesktopSensor`), otherwise the processor.
  - Graphics card always / Processor always.
  - Processor mode uses half the cores (4 threads were as fast as 8 in the try-out) to keep heat and noise down.
  - A separate choice for "while a full-screen game is in front": same as usual / processor only / do not answer.
  - Thresholds live in a data file.
- The user's own preference: a quiet PC during prompts, a short dip in game performance is fine (so: graphics card).

## Step 2 plan (proposed 2026-12-05, awaiting go-ahead)
Goal of the step: right-click her, type, get a real answer from the local model. No search, no downloader, no outside providers yet.
Search gets its interface in its own step, when there is a real source behind it (no interface with only a fake).

New folder `src/Chat/`:
- `ChatBrain.cs`: `IChatBrain` (ask with a list of messages, text arrives in pieces through a callback, can be cancelled; null/error in words on failure) and `ChatBrainFake`.
- `ChatBrainOpenAi.cs`: the one client for every OpenAI-style endpoint (address, optional key, model name), streaming. Uses .NET's HttpClient (Godot's HTTPRequest cannot stream), results handed back to the main thread.
- `ModelHelper.cs`: `IModelHelper` + the real one + a fake. Starts llama.cpp's server hidden on 127.0.0.1 with a free port and a random key per run (other programs and web pages cannot use it), learns "ready" from the server's own output (no polling), stops it after idle minutes (one-shot timer) and on quit; tied to her process so it cannot be left running if she crashes (Windows job object, in the platform layer). Failures in plain words: program missing or blocked (antivirus), model file missing, died on start; falls back from graphics card to processor once.
- `Persona.cs` + `assets/data/persona.json`: who she is, how she talks, example lines, length rule, mood per mischief level, tokens for the user's name and the time of day.
- `ChatDirector.cs`: one conversation: rolling history (in memory only), builds the request, streams into the window, "thinking" face while waiting (faces.json moments `chat_thinking`, `chat_answer`), cancels when the window closes.
- `ChatWindow.cs`: the prompt window (own borderless window in the contract's style): scrolling reply above, one input line below; Enter sends, Escape closes. Opens beside her on the side with more room, clamped to her screen. Art: a small note panel drawn by `make_scroll.py` in the scroll's style.

Changes elsewhere:
- `BodyController.OnSpriteInput`: right button = new event `AskedToTalk` (ignored while carried, hidden, or during the intro). While the window is open she stands still facing the front; closing lets her roam again.
- `AppTray`: 'Talk to Lily'. `DebugWindow`: section 'Chat' (open the window, ask a fixed question, start/stop the helper, show its state).
- `AppMain`: wiring. Settings in user://settings.cfg [chat]: `folder` (where runtime and models live; default her user data folder, changeable because models are large), `model`, `use` (graphics / processor; Auto comes with the hardware advisor), `idle_minutes`.
- No contract clause for plain chat (the user starts it, nothing leaves the PC). Clauses still decide what she is told: window titles only under Clause 3, weather only under Clause 6. Outside providers and search become opt-in settings in their own steps.

Parts:
1. Helper, client, persona, director, quiet test (`TestChat`, fakes only: no process, no network). Plus one headless real check: `-- --chatask="..."` starts the real helper, prints her answer, quits.
2. Window, right-click, tray entry, debug section. First point where the user can test: real answers from Gemma 3 4B.
3. Persona tuning against the real model (less "shiny", kinder when the user is down), error messages, idle stop.

The folder setting can point at any drive.

## Step 2, part 1: built (2026-12-05)
As planned above, with these differences: technical settings got their own data file (`assets/data/chat.json`); the problem wordings (her line + a plain hint) live in `persona.json`; an answer that ran out of room is cut back to its last whole sentence (the model's stream says so); the helper runs at below-normal priority. What is in the code and how to run the headless check: see the project's CLAUDE.md.
Real runs with Gemma 3 4B: the persona holds ("long things are not for small kobolds"), she remembers the conversation, is kinder about a rough day, says "I do not know" for news and sums. Still to tune in part 3: cool answer to "do you like me?", "watching" in most lines.

## Step 2, part 2: built (2026-12-05)
The note, the right-click, the tray entry, the debug section and the wiring, as planned. Added beyond the plan: the sheet can be dragged by its edge; the note's words are data (`chat.json`, `window`); hiding her closes the note; `--chatsave`. Not seen on screen yet. Open point for the provider step: `Brain.ChatFacts` hands the front window's title to the model under Clause 3, which is fine only while the model runs on this computer.

## Step 2, part 3: persona rewritten (2026-12-06)
The user tried the note and found her "really bad": curt, cryptic, dismissive, seemingly without memory. Cause: the persona told her to be short, to tease, not to admit fondness, never to sound helpful and to say "I do not know" when unsure; all examples were snarky one-liners. **The user's rule: in the note she is generally helpful, cute and nice about it; not dismissive, sarcastic or mean.** The mischief choice only colours the tone there.
Changed: persona texts, example conversations with follow-ups, 2-4 sentences, more room (240 tokens), temperature 0.5, 10 remembered exchanges, markdown marks stripped. Compared on a fixed set of 17 questions (the user's own conversation among them), before and after, in the scratch folder's results.
Left for the search step: facts (cooking times, populations, sums) are only as good as a 4B model.

## Step 4, first slice: looking things up in Wikipedia (2026-12-06)
Built after the user's Kingdom Hearts talk (invented names, wrong lore). Opt-in tick on the settings sheet; only search words leave the PC. The model picks the search words (or NONE) itself, one request fetches the best article, code picks the fitting passages, they go right before the question. Details and the rate-limit lesson (one request per look-up, obey Retry-After): see the project's CLAUDE.md. Left for later slices: news feeds, a calculator, tables, other languages.
