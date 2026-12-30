# Folio • a stationery counter

Folio is an AI-assisted practice project for a single store. A clerk checks availability and sells units. A manager sees total sales. The demo uses six synthetic SKUs and one product per order.

## First ten minutes

From this directory with Docker Compose v2 installed, run `docker compose up --build`. Open http://127.0.0.1:8000 after startup. Sign in as **clerk** with **clerk-demo**. Search PA-01, order 2 grid notebooks, and watch 18 become 16. Sign out. Use **manager** with **manager-demo**. Expect one order, two units and $17.00 on a fresh database. Reload to check persistence. Stop with Ctrl+C then `docker compose down`. This keeps the named volume. Use a new Compose project name with -p for a fresh demo after stopping the first one.

In a second terminal run `docker compose exec desk pytest -q -p no:cacheprovider` while nobody is ordering. The tests insert and remove their own SKU. For the browser test use a fresh seed before any manual orders. In a Python 3.12 virtual environment run `pip install playwright==1.52.0`, `python -m playwright install chromium`, then `python browser.py`. This creates one demo order.

Without Docker, set DATABASE_URL to an empty dedicated PostgreSQL database, run npm ci and npm run build with Node 22+, then pip install -r requirements.txt in a Python 3.12 virtual environment and run uvicorn app:app. The build must happen first because FastAPI serves dist. Restart after API changes and rebuild after UI changes.

## Trace one click

1. Open browser developer tools and select Network. In main.tsx, submit converts the quantity field to a number and sends JSON to POST /api/orders. The browser attaches an HttpOnly session cookie. A first visit can show a normal 401 on /api/me before login.
2. In app.py, staff looks up the session and role. Pydantic checks that qty is an integer from 1 to 999. The server gets the price from PostgreSQL. The client only supplies SKU and quantity.
3. Read place alongside schema.sql. One conditional UPDATE reserves stock. If no row qualifies, a 409 tells the client to refresh. Otherwise INSERT records the employee and unit price. Both changes commit together when the connection block exits. An exception rolls both back.
4. A 201 returns the new ID. React increments revision to fetch fresh counts and manager totals. This extra round trip avoids computing a second version of stock in the browser. Other open tabs need a refresh.

## Five interview prompts

- **Why use TypeScript and Pydantic together?** Types catch mistakes during development. The API still has to check incoming data at runtime.
- **What stops two buyers taking the last unit?** PostgreSQL locks the updated row and rechecks the stock condition after a concurrent change. Run test_last_unit to see one success and one conflict.
- **Why store price twice?** Catalog prices change. The order needs its original price for accurate historical sales. Integer cents avoid fractional rounding.
- **Can a clerk view sales by typing the report URL?** The server checks the role on every report request and returns 403. Hiding the panel is only a convenience.
- **What happens if the network drops after commit?** The user might retry and buy twice. A unique request key saved with the order would make retries safe.

## Practice

First change the low-stock rule from five to four. Predict which item changes color, rebuild and check WR-02 and PA-02. Next add a manager-only count of low-stock items. Write assertions for clerk denial and the expected count before changing SQL. Finally explain the failure path from memory.

This demo uses known passwords and local HTTP. Keep it on loopback. Production would need managed identities or individual accounts, TLS, secure cookies, login throttling, migrations and backups. The tiny catalog allows substring scans and per-request connections. Revisit pooling and pagination when measurements justify them.
