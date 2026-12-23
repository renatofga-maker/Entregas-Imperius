# Speed Delivery (Entrega Certeira)

Official name: **Speed Delivery** in English and on every platform/folder/code; **Entrega Certeira** only when the app language is Portuguese.
When the app language is English, everything on screen is English (`I18N`/`I18X`/`I18P` in index.html): add the English text with every new phrase.

Delivery PWA for Livraria e Papelaria Imperius (Araçatuba-SP). Owner: Renato.
Live: https://renatofga-maker.github.io/Entregas-Imperius/ (drivers: `?m=1`, `?m=2`).
Renato tests on an iPhone 15 with Display Zoom (320×693) as a home-screen app.

## Before any work: summarize first
For every new request, first reply with a short summary (key points only):
what was asked, what you will change, and anything unclear. Then STOP and wait
for Renato to confirm ("ok", "go", "send"). Only then implement.
Reply in the language of his last message.

## Files
- `index.html`: the whole app (HTML, CSS, JS). `sw.js`: service worker.
- `ruas-aracatuba.json`, `locais-aracatuba.json`, `ibge/`: address data.
- `testes/regressao.py`: regression tests (Playwright, `harness.py`).
- Data lives in Firebase RTDB `/estado` (gc, cli, arch, bkp…). The code never deletes it.
- AI server: Cloudflare Worker `imperius-ia` (not in this repo; secrets stay in Cloudflare).

## Publish (after Renato confirms)
1. `git pull -q` first (other sessions push too).
2. Change code; add a test to `testes/regressao.py` for each fix.
3. Bump `const VER` in index.html AND `V` in sw.js (same number).
4. `node --check` the inline JS and sw.js; run `python3 testes/regressao.py`: all must be ok.
5. Commit as renatofga-maker, push to main, check the Pages deploy finished.
6. Report in 2–4 lines: what changed and how to see it on the phone.

## Rules
- Never commit secrets. Never ask for, type or store the PIN; Renato types it himself.
- Tests are public: no real client names or addresses in them.
- Live data is read-only for testing (override `save`/`push` first).
- Layout must fit 320×693 without overflow.
- Backup to Renato's PC (C:\Speed Delivery App\Backup do app; before Renato renames it: C:\Smart Deliveries App\Backup do app) only every 3 days, not on every push.

## Compact instructions
Keep: the current request, files changed, test results, open issues. Drop old screenshots and logs.
