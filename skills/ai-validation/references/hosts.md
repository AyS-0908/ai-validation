# Handing the page over, app by app

Read when `SKILL.md` § 4 sends you here: your app's own way to open the page and to hand his answers back. Desktop apps first; the web apps' way is kept as it was, never retested.

## Opening the page in his browser (`SKILL.md` § 4 step 1)

- Your commands run on his computer (Claude Code, Codex, Antigravity, a terminal): `build <validation folder> --open` opens `page.html` for him once nothing is left to fix (else open it yourself: Windows `cmd /c start "" "<path>"`, or in PowerShell `Invoke-Item '<path>'`; macOS `open "<path>"`), and give the full path of the `page:` line; he can open it again by double-click, in Edge or Chrome.
- Claude desktop app: never a `file:///` link; one clicked there opens a preview where the form cannot be used. Never its browser pane either: a page served there runs, but « Valider » cannot copy his answers (checked 2026-12-20).
- ChatGPT desktop app (Codex): the clickable Markdown link first, the `page:` path with `/`, no `file://`: `[Open the validation page](C:/Project/validation/choices/page.html)`.
- Your commands run in a cloud sandbox, not on his PC (Claude Desktop's chat, a web app; the page sits in this session's own folder): hand `page.html` as a file to download; he opens the downloaded file by double-click; then the same steps, the paste back included.
- A page holding a diagram opens by these same ways: its editor is inside the file and loads nothing. On Claude it is never drawn in the chat: the artifact (`SKILL.md` § 4), or, no artifact tool listed, the way above that fits.

## Handing his answers back

Tell him the one gesture of the place in use, never the others:

- His browser: `SKILL.md` § 4 step 3.
- A window (`references/window.md`): « Valider » sends the answers (Claude Desktop: when they wait in the chat's box, he presses Enter); nothing arrives → he clicks the copy button and pastes.
- A drawing in the Claude chat (`references/claude-chat.md`): « Valider » puts his answers in his message box, he presses Send.
- A Claude artifact (`references/claude-artifact.md`): « fait » suffices.
- Nothing to validate on the page (`SKILL.md` § 4): the same gesture, by « Envoyer mes commentaires » in place of « Valider »; the copy button is « Copier vos commentaires »; his text holds `ENVOYÉ`.

An English page: “Validate”, “Copy your answers”, “See the text the AI will read” (every label: `references/page.md`'s table); he writes “done” where this file says « fait ».
