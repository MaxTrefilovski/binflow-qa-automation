# Binflow | Warehouse QA portfolio

A self-contained demo warehouse and a regression suite for inventory integrity. Built with Python, pytest, Playwright and Requests. All records are fictional. No external warehouse services or real customer data are used.

![Inventory after cycle count](preview.png)

## Run the demo

Python 3.12 is sufficient for the application. From the project root run:

~~~sh
python app.py
~~~

Visit http://127.0.0.1:8765 and sign in with **demo / demo**. Stop with Ctrl+C. The Russian interface uses two bins (A and B). Restarting resets the in-memory stock. Local training only; the fixed login, volatile sessions and in-memory ledger are not intended for deployment.

## Run the tests

Use a fresh virtual environment. On Windows activate it with .venv\Scripts\Activate.ps1. On Linux use source .venv/bin/activate.

~~~sh
python -m venv .venv
# Activate before installing dependencies
python -m pip install -r requirements.txt
python -m playwright install chromium
python -m pytest -v --alluredir=results --clean-alluredir --html=report.html --self-contained-html
~~~

Open report.html directly. With Java and Allure CLI 2 installed, run **allure serve results**. GitHub Actions also builds a single-file Allure report and uploads both reports as artifacts. The app does not need to be running. Each test starts an isolated server on a random loopback port. To use installed Chrome in PowerShell set $env:BROWSER_CHANNEL="chrome".

## Coverage and test design

| Risk | Test input | Expected outcome |
|---|---|---|
| Overselling | Two concurrent shipments of the last 9 TP-04 units | One 200, one 409, zero left, one ledger entry |
| Lost units | Move all 32 BX-01 units from A to B | A=0, B=44 |
| Partial writes | Invalid transfer, insufficient stock or invalid quantity | Stock and history unchanged |
| Incorrect count | Set stock to 999999, 2, then 0 | Replace the previous value each time |
| Stale browser | Receive 7 via API and refresh UI | A=39, total=154 |
| Duplicate SKU | Create AA twice | 409 and original name retained |
| End-to-end | Create, rename, receive 20, move 8, ship 3, count A=0 | A=0, B=5; verify B via independent API session |
| Invalid credentials | Incorrect password, valid login, logout | Error, dashboard, login screen |

15 API cases including parametrization and 4 browser cases. See tests/test_api.py and tests/test_ui.py. The UI page object centralizes selectors. Allure includes an inventory screenshot. Parallel HTTP requests exercise contention but cannot prove race freedom. Browser coverage is Chromium only. Database durability, external integrations, accessibility and performance are outside this demo.

## HTTP contract

All routes use POST with a JSON object; /stock is read-only. POST /login with {"user":"demo","password":"demo"} and send the returned token as X-Session. Use {} for /stock and /logout.

- /create and /rename take sku and name. SKU is 2–16 uppercase letters, digits or hyphens.
- /receive, /ship and /count take sku, bin and integer qty up to 999999. Only /count accepts zero.
- /move also requires to, a different bin. Example: {"sku":"BX-01","bin":"A","to":"B","qty":4}.
- Errors: 400 invalid input, 401 missing or expired session, 404 unknown item, 409 duplicate or insufficient balance.

This is an AI-assisted portfolio demonstration, independent of production work.
