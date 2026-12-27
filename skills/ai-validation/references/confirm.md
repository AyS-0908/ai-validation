# A correction round confirmed in the chat (`CONFIRM:`)

Read when `route` prints `CONFIRM: …` (`SKILL.md` § 3): a later round where you only applied his corrections to text items. No page.

1. Run, from this skill's folder:

```
python -B scripts/validation.py confirm <validation folder>
```

2. Show him the lines between `--- message ---` and `--- answers.txt ---` exactly as printed: each changed text with its changed words in bold, then the old words (`seen\` holds the version he last read); its own decisions as a list he may untick (`Dnn : décoché` per unticked one).
3. Ask the questions it names as for `CHAT:` (`SKILL.md` § 3); buttons only where this host offers a choice tool and the items are 4 or fewer.
4. He asks for a whole text → `python -B scripts/validation.py confirm <validation folder> --whole <Vnn>`, shown as printed.
5. His reply → `answers.txt` from the lines after `--- answers.txt ---`: each `<…>` replaced by his answer, an item's by his yes (`bon pour moi`) or his no (`à corriger — <his words>`), every other line kept as printed, the `chat-id` line last. His reply naming no item, or read two ways → ask it back in one line. English: `approved` / `to fix`.
6. Then `SKILL.md` § 5 `read --paste`: its `validated:` is his approval, given in the chat; the record holds the same `VALIDÉ` line as his click on « Valider ». A no → correct, then `route` again.

A corrected item keeps its `Votre verdict` as `read` wrote it: emptied, the round never goes to the chat. An image, video, sound, web page, planning or diagram is approved on the page.
