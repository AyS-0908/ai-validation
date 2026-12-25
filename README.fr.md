# ai-validation

**Toutes les questions de votre IA sur une page web visuelle et modifiable, DANS le chat.**

Version de test, gratuite pour un usage non commercial. [English version](README.md)

Quand une IA attend de vous plusieurs décisions, ou votre accord sur un texte, une image, une vidéo ou une page web, elle écrit souvent un long message. Avec ce plugin, elle prépare une page : vous cliquez vos choix, vous commentez ce que vous voulez changer, vous cliquez « Valider », et l'IA lit vos réponses.

La page est en français pour un lecteur français, en anglais pour tout autre.

## Installer

| Appli | Ce que vous faites |
|---|---|
| Claude (appli de bureau) | « Plugins », « Ajouter », « Ajouter une marketplace », collez `https://github.com/AyS-0908/ai-validation`, puis « Ajouter » sur le plugin. Activez la synchronisation automatique (« Sync automatically ») pour recevoir les nouvelles versions. |
| ChatGPT sur ordinateur (Codex) | Collez la phrase ci-dessous dans un chat. |
| Antigravity | Collez la phrase ci-dessous dans un chat. |
| ChatGPT et Gemini dans le navigateur | Pas pris en charge pour l'instant. |

> Installe le plugin ai-validation depuis https://github.com/AyS-0908/ai-validation en suivant son fichier INSTALL.md.

Sauf si vous avez changé ses réglages, l'appli vous demande votre accord avant chaque commande. Une fois le plugin installé, fermez-la puis rouvrez-la. Après une mise à jour, ouvrez une nouvelle discussion : celles qui étaient déjà ouvertes gardent l'ancienne version.

## L'utiliser

Dites « page de validation » dans un chat, ou laissez l'IA proposer la page quand elle a beaucoup de questions.

- Claude : la page s'affiche dans la discussion (repliée : cliquez pour l'ouvrir). Répondez, cliquez « Valider » : vos réponses arrivent dans votre zone de message, appuyez sur Envoyer. Sur téléphone, la page ne s'affiche pas dans la discussion : dites-le dans votre demande (« page de validation, je suis sur téléphone ») ou écrivez « lien ». Sur ordinateur, rien ne s'affiche ou elle reste sur « Chargement de la page… » ? Écrivez « lien » aussi. Pour une page longue ou avec des images, l'IA vous donne ce lien d'elle-même : la page s'ouvre dans Claude, visible par vous seul ; cliquez « Valider », puis écrivez « fait ».
- ChatGPT sur ordinateur et Antigravity : la page s'ouvre dans une fenêtre du chat. Cliquez « Valider » : vos réponses arrivent seules à l'IA.
- Pas de fenêtre ? La page s'ouvre dans votre navigateur. Cliquez « Valider », puis collez vos réponses dans le chat.

## Où vont vos réponses

- Claude : la page et vos réponses restent dans votre conversation et dans le dossier `validation` de votre projet ; une page ouverte par son lien est enregistrée dans votre propre compte Claude, en privé. Pour afficher la page dans la discussion, sa présentation (jamais vos questions ni vos réponses) est chargée depuis une adresse publique, jsDelivr.
- ChatGPT sur ordinateur, Antigravity et votre navigateur : la page et vos réponses restent sur votre ordinateur, dans un dossier `validation` de votre projet. L'IA que vous utilisez les lit, comme tout ce que vous lui écrivez.

Quand vous écrivez « fait » après avoir répondu dans votre navigateur, l'IA lit votre presse-papiers pour y trouver vos réponses ; elle n'utilise rien d'autre de ce qu'il contient.

Ce plugin n'envoie rien à son auteur.

## Ce qu'il lui faut

Python 3 sur votre ordinateur. Dans ChatGPT, aussi Git pour installer le plugin et Node.js 20 ou plus récent pour afficher la fenêtre. L'IA vous dit quand il en manque un, et ne l'installe que si vous êtes d'accord. Claude sur le web n'a besoin d'aucun des trois.

## Vos retours

Ouvrez une « issue » sur cette page.
