# Cafe & Wifi REST API

![Tests](https://github.com/Zizu2/cafe-wifi-api/actions/workflows/tests.yml/badge.svg)

*University academic project.*

A REST API built with Flask and SQLAlchemy that serves data on London cafes that are good for working: wifi, power sockets, toilets, whether you can take calls, and coffee prices. Based on the Day 66 project from the *100 Days of Code: The Complete Python Pro Bootcamp* course by Dr. Angela Yu. Includes automated tests that run on every push.

**Tech:** Python 3.10+, Flask 3, Flask-SQLAlchemy 3.1 (SQLAlchemy 2.0 style), SQLite, pytest, gunicorn.

## Endpoints

| Method | Endpoint | Input | Success | Errors |
| --- | --- | --- | --- | --- |
| GET | `/random` | – | 200 `{"cafe": {...}}` | 404 if the database is empty |
| GET | `/all` | – | 200 `{"cafes": [...]}` sorted by name | – |
| GET | `/search?loc=Peckham` | query param `loc` (any capitalisation) | 200 `{"cafes": [...]}` | 400 no `loc`, 404 none found |
| POST | `/add` | form fields (see below) | 201 `{"response": {"success": ..., "id": 22}}` | 400 missing fields, 409 duplicate name |
| PATCH | `/update-price/<id>?new_price=£3.00` | path id, query param `new_price` | 200 | 400 no price, 404 unknown id |
| DELETE | `/report-closed/<id>?api-key=TopSecretAPIKey` | path id, `api-key` as query param or header | 200 | 403 wrong key, 404 unknown id |

`POST /add` form fields (send as `x-www-form-urlencoded` or `form-data`):

- Required: `name`, `map_url`, `img_url`, `loc`, `seats` (e.g. `20-30`)
- Optional true/false: `sockets`, `toilet`, `wifi`, `calls` (accepts `true/false`, `1/0`, `yes/no`, `on`)
- Optional: `coffee_price` (e.g. `£2.80`)

## Run it locally

```bash
git clone https://github.com/Zizu2/cafe-wifi-api.git
cd cafe-wifi-api

# create and activate a virtual environment
python -m venv venv
venv\Scripts\activate          # Windows
source venv/bin/activate       # macOS / Linux

pip install -r requirements.txt
python main.py
```

Open http://127.0.0.1:5000. The home page lists every endpoint, and `/random`, `/all` and `/search` can be opened straight in the browser.

The sample database (`instance/cafes.db`, 21 cafes) is included, so the API works immediately after cloning.

## Try the endpoints

**Postman:** create a request for each row of the table above. For `/add`, choose Body → `x-www-form-urlencoded`. For PATCH and DELETE, put `new_price` / `api-key` in the Params tab.

**curl** (on Windows, use Git Bash or PowerShell's `curl.exe`):

```bash
curl http://127.0.0.1:5000/random
curl "http://127.0.0.1:5000/search?loc=peckham"
curl -X POST http://127.0.0.1:5000/add \
     -d "name=My Cafe" -d "map_url=https://maps.google.com" -d "img_url=https://example.com/cafe.jpg" \
     -d "loc=Soho" -d "seats=10-20" -d "wifi=true" -d "sockets=false" -d "coffee_price=£3.00"
curl -X PATCH "http://127.0.0.1:5000/update-price/1?new_price=£2.90"
curl -X DELETE "http://127.0.0.1:5000/report-closed/1?api-key=TopSecretAPIKey"
```

## Run the tests

```bash
pytest -v
```

The 10 tests cover every route, including the error cases. Each test runs on a temporary copy of the database, so your `cafes.db` is never changed.

## Configuration

| Environment variable | Default | Purpose |
| --- | --- | --- |
| `CAFE_API_KEY` | `TopSecretAPIKey` | Key required by `DELETE /report-closed` |
| `DATABASE_URL` | `sqlite:///cafes.db` (in `instance/`) | Database location |

Set a real `CAFE_API_KEY` on any public deployment, so strangers can't delete cafes.

## Deploy it online (Render, free tier)

1. Push this repo to GitHub.
2. On [render.com](https://render.com), choose New → Web Service and connect the repo.
3. Build command: `pip install -r requirements.txt`. Start command: `gunicorn main:app`.
4. Under Environment, add `CAFE_API_KEY` with a secret value.
5. Deploy. You get a public URL like `https://cafe-api-xxxx.onrender.com` that anyone can call.

Notes: gunicorn only runs on Linux and macOS, so use `python main.py` on Windows; Render runs Linux. On the free tier the app sleeps when idle, so the first request takes about 30–60 seconds. SQLite changes (adds, deletes) are lost whenever Render restarts or redeploys, and the database goes back to the committed sample data. That's fine for a demo. For permanent data, use a hosted PostgreSQL database and set `DATABASE_URL`.
