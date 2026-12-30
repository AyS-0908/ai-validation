# After his answers, the chat (`CONFIRM:`)

Read when `route` prints `CONFIRM: …` (`SKILL.md` § 3): he answered once, and the chat can show what is left. No page.

1. Run, from this skill's folder:

```
python -B scripts/validation.py confirm <validation folder>
```

2. Show him the lines between `--- message ---` and `--- answers.txt ---` exactly as printed, nothing left out: his yes covers what it shows. Each text to approve: its changed words in bold, then the old words, or the whole text when no copy of what he read was kept; his decisions as recorded, one line each; your own decisions as a list he may untick (`Dnn : décoché` per unticked one).
3. Ask the questions its first line names as for `CHAT:` (`SKILL.md` § 3), a « pas clair » one explained again first, an irreversible choice said so; buttons only where this host offers a choice tool and the items are 4 or fewer.
4. He asks for a whole text → `python -B scripts/validation.py confirm <validation folder> --whole <Vnn>`, shown as printed.
5. His reply → `answers.txt` from the lines after `--- answers.txt ---`: each `<…>` replaced by his answer, an item's by his yes (`bon pour moi`) or his no (`à corriger — <his words>`), a decision he changes by his new answer, every other line kept as printed, the `chat-id` line last. His reply naming no item, or read two ways → ask it back in one line. English: `approved` / `to fix`.
6. Then `SKILL.md` § 5 `read --paste`: its `validated:` is his approval, given in the chat; the record holds the same `VALIDÉ` line as his click on « Valider ». A no → correct, then `route` again.

Leave each `Votre verdict`, `Votre décision` and `CHAT …` line as `read` wrote it. `confirm` refuses (exit 1) → the page, as its line says: an image, video, sound, web page, planning or diagram not approved yet, a document he never saw, or a text over 500 words with no copy of what he read.
