# Install ai-validation (for the AI that the user asked)

The user pasted one sentence and is not a technical person. Follow the part of the app you run in, in this order, and nothing else. Speak the user's language, in plain words. Ask before you install any program. Never edit another setting of the app. A step fails → stop, say in one sentence what failed and what the user can do.

## 1. What the computer needs

- Python 3: `python --version`, else `py -3 --version`, else `python3 --version`. One of them prints `Python 3.` followed by a number → go on.
- Node.js 20 or later: `node --version`. In Antigravity a missing Node.js is no problem: the app has its own.
- ChatGPT desktop app only, Git: `git --version`.
- One is missing → say which one and what it is for (Python prepares the page; Node.js shows it in the chat; Git downloads the plugin), and ask for a yes. After the yes:
  - Windows: `winget install -e --id Python.Python.3.14`, `winget install -e --id OpenJS.NodeJS.LTS`, `winget install -e --id Git.Git`. A program just installed is seen only after the app is closed and opened again: ask the user to do it, then to paste the same sentence.
  - macOS: give the user the official page, https://www.python.org/downloads/, https://nodejs.org/ or https://git-scm.com/, and wait until the installer is finished.
- Refused, or the computer blocks it (a company's rules) → never work around it. No Python: stop, the plugin cannot work. No Node.js: go on, the page will open in the browser.

## 2. ChatGPT desktop app (Codex)

```
codex plugin marketplace add AyS-0908/ai-validation
codex plugin add ai-validation@ai-validation
codex plugin list
```

The list shows `ai-validation@ai-validation` as `installed, enabled` → part 4.

`codex` not found → ask the user to open « Plugins » in the app and say whether a button adds a marketplace from an address; if not, stop and say that this app cannot install the plugin yet.

## 3. Antigravity

```
agy plugin install https://github.com/AyS-0908/ai-validation
agy plugin list
```

The list shows `ai-validation` → part 4.

`agy` not found, or it refuses the address → ask for a yes, then download https://github.com/AyS-0908/ai-validation/archive/refs/heads/main.zip and put the content of its one folder in `~/.gemini/config/plugins/ai-validation/`, so that `~/.gemini/config/plugins/ai-validation/plugin.json` exists.

## 4. Tell the user

Say that the plugin is installed, that the app must be closed completely and opened again once, and that « validation page » (« page de validation ») in a new chat then shows the page.

## Claude

The user does it in the app, no command: « Plugins », « Add », « Add marketplace », the address https://github.com/AyS-0908/ai-validation, then « Add » on the plugin. No window in Claude: the page opens in the conversation.

## Update

- Claude: by itself when « Sync automatically » is on for this marketplace; else « Check for updates ».
- ChatGPT desktop app: `codex plugin marketplace upgrade ai-validation`, then `codex plugin add ai-validation@ai-validation`, then close and reopen the app.
- Antigravity: the command of part 3 again, then close and reopen the app.

## Remove

- Claude: « Plugins », the plugin, « Remove ».
- ChatGPT desktop app: `codex plugin remove ai-validation@ai-validation`, then `codex plugin marketplace remove ai-validation`.
- Antigravity: `agy plugin uninstall ai-validation`.
