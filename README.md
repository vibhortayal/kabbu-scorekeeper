# Kabbu Scorekeeper

A browser scorekeeper and rules guide for the card game Kabbu (2–8 players). Open `index.html`, or publish with GitHub Pages.

## How scoring works in the app
- Each round: enter every player's card total and pick who called Kabbu.
- A Kabbu call **succeeds** if the caller has the unique lowest total. If the caller is tied for lowest, or not the lowest, the call **fails** and the app adds +50 to the caller only. Everyone else keeps their real total.
- The app tracks successful and failed Kabbus for each player.
- Optional end score. When a player reaches it, the lowest total wins. If totals are tied, more successful Kabbus wins, then fewer failed Kabbus. If players are still tied, play one more round.

## Features
- Saves the game in the browser, so a refresh does not lose scores
- Round history as a collapsible table; tap a score to fix a typo, tap ○ to change the caller; undo last round
- Quick buttons for the ± sign and the +30 penalty
- "Card powers" tab: what each drawn card does, for a quick look during play. A floating "Cards" button opens it as a sheet without leaving the scorekeeper. Open it directly with `#cards`
- Finish a game to keep it in Past games; share the standings as text
- Installable and works offline (PWA)

## Tests
```
pip install playwright && playwright install chromium
python3 tests/run_tests.py
```
