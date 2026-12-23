# LEON Home

Room and price page for brokers. Plain HTML, no framework.

| Path | What it is |
|---|---|
| `index.html`, `img/`, `fonts/`, `*.png` | The website (everything except `fonts/` is generated) |
| `src/build.py` | Prices, rooms, addresses, text |
| `src/logo.png` | Logo for the tab icon |
| `src/style.css`, `src/app.js` | Look and clicks |

To change the site: edit a file in `src/`, run `python3 src/build.py`, then commit and push.
The build needs Pillow and the original photos in `../bnb photo` (not in this repo).
