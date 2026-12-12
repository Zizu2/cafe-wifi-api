"""Automated tests for every route. Run with:  pytest -v

Each test gets a fresh copy of the sample database, so tests never change your real cafes.db.
"""
import importlib
import os
import shutil
import sys
from pathlib import Path

import pytest

PROJECT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT))


@pytest.fixture()
def client(tmp_path):
    db_copy = tmp_path / "cafes.db"
    shutil.copy(PROJECT / "instance" / "cafes.db", db_copy)
    os.environ["DATABASE_URL"] = f"sqlite:///{db_copy}"
    import main
    importlib.reload(main)  # rebuild the app so it uses the copied database
    main.app.config["TESTING"] = True
    yield main.app.test_client()
    os.environ.pop("DATABASE_URL", None)


NEW_CAFE = {
    "name": "Test Cafe", "map_url": "https://maps.example/test", "img_url": "https://img.example/test.jpg",
    "loc": "Soho", "seats": "10-20", "sockets": "false", "toilet": "0", "wifi": "true", "calls": "on",
    "coffee_price": "£3.10",
}


def test_home(client):
    assert client.get("/").status_code == 200


def test_random(client):
    r = client.get("/random")
    assert r.status_code == 200 and "name" in r.json["cafe"]


def test_all(client):
    r = client.get("/all")
    assert r.status_code == 200 and len(r.json["cafes"]) == 21


def test_search_found_any_case(client):
    assert client.get("/search?loc=peckham").status_code == 200


def test_search_not_found(client):
    assert client.get("/search?loc=Atlantis").status_code == 404


def test_add_and_booleans(client):
    r = client.post("/add", data=NEW_CAFE)
    assert r.status_code == 201
    cafe = client.get("/search?loc=Soho").json["cafes"][0]
    assert cafe["has_sockets"] is False and cafe["has_toilet"] is False
    assert cafe["has_wifi"] is True and cafe["can_take_calls"] is True


def test_add_missing_fields(client):
    assert client.post("/add", data={"name": "Only a name"}).status_code == 400


def test_add_duplicate(client):
    client.post("/add", data=NEW_CAFE)
    assert client.post("/add", data=NEW_CAFE).status_code == 409


def test_update_price(client):
    assert client.patch("/update-price/1?new_price=£9.99").status_code == 200
    assert client.patch("/update-price/1").status_code == 400
    assert client.patch("/update-price/9999?new_price=£1").status_code == 404


def test_delete(client):
    assert client.delete("/report-closed/2?api-key=wrong").status_code == 403
    assert client.delete("/report-closed/2?api-key=TopSecretAPIKey").status_code == 200
    assert client.delete("/report-closed/2?api-key=TopSecretAPIKey").status_code == 404
    assert client.delete("/report-closed/3", headers={"api-key": "TopSecretAPIKey"}).status_code == 200
