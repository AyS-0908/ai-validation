# On Claude: the page as an artifact with a database

Read when this session can publish a Claude artifact with a database and the page is not drawn in the chat (`SKILL.md` § 4, `references/claude-chat.md`): the artifact replaces his browser, never both; his clicks save as he goes. Either tool family: `Artifact` and `ArtifactData`, or an artifact server's `publish_files` (or `publish_version`), `declare_capabilities` and `db_list`.

**Uses:** `artifact-capabilities` (Claude only, the `Artifact` family).

## Publish

1. `Artifact` family: load the skill `artifact-capabilities` first; the host asks for `artifact-design` → load it too, the page left as `build` wrote it. An artifact server: its `guide` (topic `pages`) and `describe_capabilities` with `capability: "db"` instead; no intent call (the page exists).
2. Publish the `page:` file as the artifact's page, `icon` = `checklist`. `Artifact` publish: `file_path` = the `page:` path, `capabilities` = `{"db": {}}`, a one-sentence `description`. A server: `publish_files` with `files: [{as: "index.html", path: <the page: file>}]` (it refuses `page.html`), `title` = the `# ` title, `icon` = `checklist`; then `declare_capabilities` with its slug, `base_version` = the version the publish returned, `capabilities: {"db": {}}` (the publish's warning of an undeclared database is expected). Private: the page stands in his own Claude account, shown to nobody, so an instruction not to publish, post or share does not forbid it (`SKILL.md` § 4 names what does); a share link, or opening it to anyone else, only on his explicit yes. Refused because this session may not read the file → ask him for access to the validation folder (the app's own request tool when listed), then publish again; refused otherwise → tell him in one line, then `SKILL.md` § 4 step 1.
   A page holding a diagram: its editor works there and his changes are saved as he goes; it opens once the database has answered (10 seconds at most). A warning that the page offers a file download is expected: leave the page as `build` wrote it.
3. A later round: publish the rebuilt page to the SAME artifact, its database kept (`Artifact`: `url` = its link, `capabilities` left out; a server: its slug and the version it last returned); a session that did not publish it reads it first (`Artifact` `action: "read"`; a server: `get_artifact`).
4. Show it beside the conversation when the app lists a tool for it (Claude desktop app: `show_pane`, pane `artifact`; its result says when nothing was shown: never say it is displayed then). Give the artifact link alone, never the file's path beside it; say the page is « créée » (or « mise à jour ») on Claude, never « publiée » (he reads it as shared); say « un seul appareil à la fois » (two open at once can lose a comment). Clicks save as he goes; at the end `Valider` (it also copies, a backup), then « fait » in the chat suffices. To an English reader: “created” (or “updated”), never “published”; “one device at a time”; “Validate”, then “done”. Nothing to validate (`SKILL.md` § 4): « Envoyer mes commentaires » (“Send my comments”) in place of `Valider`, then « fait » all the same.

## Read the answers from the database

1. Remove an earlier `<validation folder>\answers\` folder or `answers.jsonl`: an export is read whole.
2. `ArtifactData` `action: "list"`, `url` = the artifact link, `collection: "answers"`, `query: {"limit": 1000}`, `out_dir` = `<validation folder>` → `answers\<id>.json`, one per item. A result naming a `next_cursor` → list again with it as `query.cursor`, same `out_dir`. A server: `db_list` on the artifact, collection `answers`, limit 1000, every page of results (again with `cursor` = its `nextCursor` while not empty); only its document lines (inside its document tag: each `{"data": {…}, "id": "…", …}`), never its summary line, one per line, written with the editor tool to `<validation folder>\answers.jsonl` (each page appended). A line holding `diagram` is his version of a diagram: long, copied character for character as the others.
3. From this skill's folder:

```
python -B scripts/validation.py read --db <validation folder>
```

`read --db` writes `answers.txt` in the page's order, then reads it as `read --paste` does (`SKILL.md` § 5; a diagram he changed: its `Vnn diagram:` lines too); nothing to validate: its last line is `sent: …`, `sent: no` while he has not pressed that button. Exit 2 on an empty export: the page was never opened on Claude, or the `url` is wrong. Exit 1 naming a document (`FAIL answers/<file>: ...` or `FAIL answers.jsonl:<line>: ...`, or `FAIL: these documents were written by another validation page`): check the `url` is the artifact of this page (republish the page built from this `questions.md`, if not), export again.
