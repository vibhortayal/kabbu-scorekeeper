# Kabbu Scorekeeper

A browser scorekeeper and rules guide for the card game Kabbu (2–8 players). Open `index.html`, or publish with GitHub Pages.

## How scoring works in the app
- Each round: enter every player's card total and pick who called Kabbu.
- A Kabbu call **succeeds** if the caller has the unique lowest total. If the caller is tied for lowest, or not the lowest, the call **fails**. The app counts it but adds no penalty. Players add penalties to the card total themselves (± , +30 and +50 buttons help). Totals are the sum of the typed scores.
- The app tracks successful and failed Kabbus for each player.
- Optional end score. When a player reaches it, the lowest total wins. If totals are tied, more successful Kabbus wins, then fewer failed Kabbus. If players are still tied, play one more round.

## Features
- Saves the game in the browser, so a refresh does not lose scores
- Round history as a collapsible table; tap a score to fix a typo, tap ○ to change the caller; undo last round
- Quick buttons for the ± sign and the +30 penalty
- "Card powers" tab: what each drawn card does, for a quick look during play. Open it directly with `#cards`
- Finish a game to keep it in Past games; share the standings as text
- Installable and works offline (PWA)

## Tests
```
pip install playwright && playwright install chromium
python3 tests/run_tests.py
```

## Keeping games safe

- Saves carry a version number. If the saved game cannot be read, the app keeps a copy of the old data (newest 3) and shows a notice with a "Copy old data" button. It no longer drops data silently.
- The app asks the browser to keep its data (`navigator.storage.persist()`), so it is not cleaned up when space is low.
- **More > Backup and restore** makes a game code (`KABBU1.…`) that holds the game and past games. Paste it into "Restore from a game code" on any phone. The same button is on the setup screen.
- Games live in the browser on one device and one web address. A different phone, a preview link or a cleared browser starts empty. Use a game code to move a game.

## Rules helper

The How to play tab has an "Ask about the rules" box. It is not AI and needs no key or server. It matches the words of a question to 31 fixed questions and shows the fixed answer, with the rules section it comes from. If nothing matches, it says it does not know and offers questions to try. The questions and answers are in the `QA` list in `index.html`. Tests check that answers agree with the written rules.

## Layout and themes

- Tabs sit at the bottom on phones and at the top on wide screens. They hide while you type a score.
- The score tab has one compact row per player: name, card total, a circle for who called Kabbu, and the running total.
- On phones the keyboard bar has `±` and `+30`. On desktop the same buttons sit in each row.
- Dark mode follows the device setting.
- "Keep screen on" (in More) uses the Wake Lock API. It shows only where the browser supports it.
- The rules helper is one search bar, a scrolling row of chips, and an "All" sheet with every question.
