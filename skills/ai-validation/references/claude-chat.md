# On Claude: the page drawn inside the chat

Read when `build --chat` printed `chat: <path>` (`SKILL.md` § 4). That drawing is THE page: no browser and no artifact as well (answers given in one copy are missing from the other). A planning: only with no image in it (else `not for the chat: …`, and its link by `SKILL.md` § 4's next rows), and by a published version of this skill whose page frame holds plannings. A diagram: never drawn here (`not for the chat: a diagram`); the page opens inside Claude all the same, its editor working, by `SKILL.md` § 4's next row.

## Show it

1. Read the file of the `chat:` line whole (a reading tool that cuts a long line or a long file → print it in parts).
2. Call the drawing tool (`show_widget`) with that text as its code, character for character: nothing shortened, reworded, corrected or added; `title` = the folder's `<slug>`, `_` between its words. The drawing checks its own copy and refuses to show a page that differs. The tool's description asks for its drawing guide (`read_me`) first: skip it, the code is ready; only a call refused for it → load it once, then call again.
3. Tell him, in his language (an English page's own words: `references/page.md`'s table; “Loading the page…”). You cannot see the drawing: say where it is, never that it shows.
   - First line of your message, before anything else (you cannot see his device, and Claude's phone apps show no drawing): « Sur téléphone ? Écrivez « lien ». » (“On a phone? Write “link”.”).
   - The page is in the chat, just above (folded: he opens it): one tab per section, « ✅ Validation » last, the advised choice already selected, a document's « Ok » already pressed; « Pas clair » asks for a new explanation.
   - He answers, then « Valider » in « ✅ Validation » puts his answers in his message box, and he presses Send, before he leaves the conversation: nothing is kept. Message box empty → the copy button beside « Valider », then he pastes.
   - He changes an answer after « Valider » → he empties his message box first, then « Valider » again.
   - Nothing to validate (`SKILL.md` § 4): the phone line stays; in place of the next two, the planning is in the chat, just above; after his first comment, « Envoyer mes commentaires » in « 💬 Mes commentaires » puts them in his message box, and he presses Send (the text then holds `ENVOYÉ`, never `VALIDÉ`).
   - Nothing shows, or it stays on « Chargement de la page… » → he writes « lien » (“link”) too.

A later round: `build --chat` again, a new drawing; only the last one counts, tell him.

## Read his answers

His message holds the line « Réponses de la page : » (“Answers from the page:”): save the lines after it, down to the `page-id` line (the line there twice, he validated twice: after the last one), unchanged, as `<validation folder>\answers.txt`, then `read --paste` (`SKILL.md` § 5). Words before that line, stuck to it, or after `page-id` are his own (a draft left in his message box, or something he tells you): never part of an answer; they contradict the answers → ask him before you act.

## It does not show

He writes « lien », sees nothing, it stays on its loading line, or says it could not be shown; or the tool refuses (other than asking for its guide) → never a second try: `SKILL.md` § 4's next rows (the artifact and its link, or step 1), as if no drawing tool were listed. He had begun to answer in the drawing → tell him to answer again there.
