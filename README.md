# Kabbu Scorekeeper

A browser scorekeeper and rules guide for the card game Kabbu (2–8 players). Open `index.html`, or publish with GitHub Pages.

## Features
- Saves the game in the browser, so a refresh does not lose scores
- Round history as a table (collapsible); tap a score to fix a typo; undo last round
- Quick buttons for the ± sign and the +30 / +50 penalties
- Round winner (lowest unique score) and round-win counts
- Optional end score, with a banner when a player reaches it
- Finish a game to keep it in Past games; share the standings as text
- Installable and works offline (PWA)

## Tests
`python3 tests/smoke_test.py` (needs `pip install playwright` and a Chromium build).
