# ai-validation

**All your AI bot questions on a visual, editable web page, INSIDE the chat.**

Test version, free for non-commercial use. [Version française](README.fr.md)

When an AI needs several decisions from you, or your approval of a text, an image, a video or a web page, it usually writes a long message. With this plugin it prepares one page instead: you click your choices, you comment what you want to change, you press « Validate », and the AI reads your answers.

The page is written in French for a French reader, in English for anyone else.

## Install

| App | What you do |
|---|---|
| Claude (desktop app) | « Plugins », « Add », « Add marketplace », paste `https://github.com/AyS-0908/ai-validation`, then « Add » on the plugin. Turn on « Sync automatically » to get the new versions. |
| ChatGPT desktop app (Codex) | Paste the sentence below in a chat. |
| Antigravity | Paste the sentence below in a chat. |
| ChatGPT and Gemini in the browser | Not supported for now. |

> Install the ai-validation plugin from https://github.com/AyS-0908/ai-validation by following its INSTALL.md file.

Unless you changed its settings, the app asks for your permission before each command. Close and reopen it once the plugin is installed. After an update, start a new conversation: one that was already open keeps the earlier version.

## Use it

Say « validation page » in a chat, or let the AI propose the page when it has many questions for you.

- Claude: the page shows inside the chat (folded: click to open it). Answer, press « Validate »: your answers land in your message box, press Send. On a phone, the page does not show inside the chat: say so in your request (« validation page, I am on my phone ») or write « link ». On a computer, nothing shows or it stays on « Loading the page… »? Write « link » too. For a long page, or one with pictures, the AI gives you that link by itself: the page opens on Claude, visible to you alone; press « Validate », then write « done ».
- ChatGPT desktop app and Antigravity: the page opens in a window of the chat. Press « Validate »: your answers reach the AI by themselves.
- No window? The page opens in your browser. Press « Validate », then paste your answers in the chat.

## Where your answers go

- Claude: the page and your answers stay in your conversation and in the `validation` folder of your project; a page opened by its link is saved in your own Claude account, private. To show the page in the chat, its look (never your questions nor your answers) is loaded from a public address, jsDelivr.
- ChatGPT desktop app, Antigravity and your browser: the page and your answers stay on your computer, in a `validation` folder of your project. The AI you use reads them, as it reads anything you write to it.

When you write « done » after answering in your browser, the AI reads your clipboard to find your answers there; it uses nothing else from it.

This plugin sends nothing to its author.

## What it needs

Python 3 on your computer. In the ChatGPT desktop app, also Git to install the plugin and Node.js 20 or later to show the window. The AI tells you when one is missing and installs it only if you agree. Claude on the web needs none of them.

## Feedback

Open an issue on this page.
