# When `read` refuses (exit 1)

Read when `read --paste`, `read --clipboard`, `read --window` or `read --db` exits 1 (`SKILL.md` § 5). `read --window` exits 2 when the window saved no text of this version of the page: his message instead (`SKILL.md` § 5). `read --clipboard` exits 2 naming the clipboard, writing nothing, when it holds no copied text of this version of the page or its `VALIDÉ` line is not his message's: his paste instead (`SKILL.md` § 5); its other exit 2 puts `answers.txt` back as it was. Nothing was written: `questions.md` (and, after `read --db`, `answers.txt`) is left byte for byte as it was.

| `FAIL` line | Do |
|---|---|
| `FAIL questions.md:<line>: ...` | fix the named line, build and send the page again |
| `FAIL answers.txt:<line>: ...`, a paste | save his text again if `answers.txt` differs from it, else ask him to copy the page's text again |
| `FAIL answers.txt:<line>: ...`, a chat reply | correct or add the lines it names (his answer naming no choice: ask it back), never ask for a copy |
| `FAIL: this text answers another version of the page` | as its last line says |
| `FAIL: this text answers the same questions, copied from a page built under another validation.id` | the folder was built again, or lost its `validation.id`: ask him in one line whether he answered this page (its title), for this very subject; yes → the same command with `--same-page` (for any later text of that same page too), never a second round of answers; no → do not read it |
| `FAIL: this text was copied from another validation page` | ask him for the text of THIS folder's page (or export its own artifact); never read the other one here |
| `FAIL: this text holds no page-id line (a chat reply) and questions.md holds an item to validate` | `SKILL.md` § 4, the page, then read its text |
| a chat confirmation (`CONFIRM:`) refused | as its `FAIL` lines say; no correction round any more → `SKILL.md` § 4, the page |
| `FAIL answers/<file>: ...`, `FAIL answers.jsonl:<line>: ...`, `FAIL: these documents were written by another validation page` (`read --db`) | `references/claude-artifact.md` § Read the answers from the database |

Each `FAIL` line says what was expected.
