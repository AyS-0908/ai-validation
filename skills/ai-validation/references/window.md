# The window inside a conversation

Read when the owner asks to install or remove the window in a chat app, or when the tool `show-validation-page` refused for another reason than `build`'s `FAIL` lines (showing it needs only `SKILL.md` § 4). Facts checked 2026-12-01 unless tagged. The install needs this skill's `scripts/mcp_app/register.mjs`: a copy of the skill without it (a plugin, a testers' package) offers no install: § Install below is not for it. In ChatGPT (Codex) and Antigravity the plugin brings the window itself: its tool not listed there → Node.js 20 or later is missing, or the app was not restarted since the install; the page goes to his browser meanwhile.

## What it is

- The same page as in his browser: the tool runs this skill's `build` on the validation folder, so `page.html` stands there as always. « Valider » (“Validate” on an English page) in the window has the program save the page's copied text beside his validation (`answers.window.txt`, byte for byte), then sends it as his next message; you run `read --window` with his message's `VALIDÉ` line (§ 5), as the tool's text says: it takes that saved text as `answers.txt` and reads it, only when that line is the saved one's. Exit 2, a line of his own, a decision printed back unlike his message's: `SKILL.md` § 5. A message the app refused in both ways drops the saved text: his paste is read. An app that refuses the message puts the text in your context instead: he then writes « fait » (“done”), and the same steps follow with that text.
- Nothing to validate on the page (`SKILL.md` § 4): « Envoyer mes commentaires » (“Send my comments”) does all of this; the line for `--stamp` is his message's `ENVOYÉ` line (`SENT`), as the tool's text says.
- A page holding a diagram: the program hands its editor to the window in pieces, never to you; his changes come in the same message and the same saved text. There its words are in a plain font, and a narrow window shows the editor's phone layout. A list of boxes in place of the drawing, or he cannot change it → `SKILL.md` § 4's one line, then the page in his browser.
- Refused (a relative or missing folder, no `questions.md`, `build`'s `FAIL` lines, no Python found): the tool's text says why, and the window says it too. `build`'s `FAIL` lines: fix them and call again; any other reason: `SKILL.md` § 4's one line, then the page in his browser.
- A page template changed since the app started the program (the skill updated meanwhile): shown all the same, from the page's own style and script; the window says so only if that page cannot run in it (it names `page.html`): then his browser.
- No window shows, or it stays on its loading line: the same line, then his browser (`SKILL.md` § 4, `references/hosts.md`). Never a question « window or browser »: he names his browser when he wants it (owner 2026-12-20). The page file always stands beside the window: never a failure.

## Hosts

- Claude Desktop (checked in its Code tab, the program set in its settings file): shows the window; « Valider » (“Validate”) sends the message, or leaves it in the chat's box: then he presses Enter (both seen, 2026-12-22). Its Cowork shows the window too (the page it left empty there: corrected 2026-12-22, not seen again since `[ASSUMED]`). A plugin installed in his Claude account shows none in the desktop app (a Claude defect, https://github.com/anthropics/claude-code/issues/115208, 2026-12-22): the tool is then not listed, `SKILL.md` § 4's next rows (the page drawn in the chat, the artifact).
- Antigravity App 2.37.0: shows it and sends the message by itself; a card at most 800 px high.
- ChatGPT desktop app (Codex) 26.1123 (`codex-cli` 0.172.0, `enable_mcp_apps` left off): shows it and sends the message by itself (checked 2026-12-03).
- No window: terminals (Codex CLI, `agy`, Claude Code in a terminal). No program of the PC at all: ChatGPT web, the Gemini app.
- Limits he meets: a message the app holds over 60 s comes by your context (he writes « fait », or “done”); the window may not keep his answers, so he validates before leaving the conversation (a line at the page's top says so); an image, video, sound or web page of several MB has not yet been carried by a real app; nor has a page holding a diagram.

## Install, per app

Only on his explicit yes for that app (one entry added to its settings); say the backup's path and the undo command once done. `node --version` fails or prints a version below 20 → say in one line that the window needs Node.js 20 or later, which he installs himself; the page stays in his browser; never install it for him.

1. The program: that folder (named above), in a copy no tool replaces (a skills folder a sync rebuilds loses its `node_modules`: use the skill's source copy). Once, in that folder: `npm ci` (Node 20 or later; it reads the npm registry).
2. The values: `<node>` = `node -p "process.execPath"`; `<server>` = that folder's `server.mjs`, absolute; `<python>` = the absolute path of the Python that runs `build` (`python -c "import sys; print(sys.executable)"`): an app started from its menu may not have the shell's PATH.
3. The key is always `ai-validation-app`: an earlier entry of that name is replaced (two programs offering `show-validation-page` would be ambiguous).
4. Restart the app after the install and after the undo.

Claude Desktop (it has no command for its servers):
- Its settings file `claude_desktop_config.json`: the one Settings > Developer > Edit Config opens `[ASSUMED]`. Seen under `%LOCALAPPDATA%\Claude-Data\<a folder>\` on one Windows PC (that folder: « the data Claude keeps for this Windows account »); elsewhere `%APPDATA%\Claude\` on Windows, `~/Library/Application Support/Claude/` on macOS `[ASSUMED]`.
- Install: `node <server's folder>/register.mjs "<settings file>" --python "<python>"`. It writes its own backup first (`<settings file>.backup-<time>`), sets the key with `<node>` = the node that runs it and `<server>` = the `server.mjs` beside it, keeps every other key, and writes nothing to a file that is absent, empty or not JSON, or that the app wrote meanwhile (then run it again).
- Undo: `node <server's folder>/register.mjs "<settings file>" --remove`.

Codex (its file `~/.codex/config.toml`):
- Install: a copy of that file beside it first (`config.toml.backup-<time>`); an earlier entry: `codex mcp remove ai-validation-app`; then `codex mcp add ai-validation-app --env AIV_PYTHON=<python> -- <node> <server>`.
- Undo: `codex mcp remove ai-validation-app`.

Antigravity (its file `~/.gemini/config/mcp_config.json`, read by the App and by `agy`):
- Install: a copy of that file beside it first; an earlier entry: `agy mcp remove ai-validation-app`; then `agy mcp add --env AIV_PYTHON=<python> ai-validation-app <node> <server>`.
- Undo: `agy mcp remove ai-validation-app`.

Never copy a backup back over the live file: Claude Desktop keeps his preferences in it and Codex rewrites the format of an entry the app manages. The undo is the remove command; a backup is for reading.
