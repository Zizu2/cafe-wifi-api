"""Cafe & Wifi REST API.

Run locally:
    pip install -r requirements.txt
    python main.py            -> http://127.0.0.1:5000
"""
import os
import random

from flask import Flask, jsonify, render_template, request
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import Boolean, Integer, String, func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

app = Flask(__name__)

# Settings come from environment variables, with defaults that work locally.
# DATABASE_URL lets tests and hosting platforms point at a different database.
app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get("DATABASE_URL", "sqlite:///cafes.db")
API_KEY = os.environ.get("CAFE_API_KEY", "TopSecretAPIKey")


# ---------- Database ----------
class Base(DeclarativeBase):
    pass


db = SQLAlchemy(model_class=Base)
db.init_app(app)


class Cafe(db.Model):
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(250), unique=True, nullable=False)
    map_url: Mapped[str] = mapped_column(String(500), nullable=False)
    img_url: Mapped[str] = mapped_column(String(500), nullable=False)
    location: Mapped[str] = mapped_column(String(250), nullable=False)
    seats: Mapped[str] = mapped_column(String(250), nullable=False)
    has_toilet: Mapped[bool] = mapped_column(Boolean, nullable=False)
    has_wifi: Mapped[bool] = mapped_column(Boolean, nullable=False)
    has_sockets: Mapped[bool] = mapped_column(Boolean, nullable=False)
    can_take_calls: Mapped[bool] = mapped_column(Boolean, nullable=False)
    coffee_price: Mapped[str] = mapped_column(String(250), nullable=True)

    def to_dict(self):
        return {column.name: getattr(self, column.name) for column in self.__table__.columns}


with app.app_context():
    db.create_all()


# ---------- Helpers ----------
TRUE_VALUES = {"true", "1", "yes", "y", "on"}
REQUIRED_FIELDS = ["name", "map_url", "img_url", "loc", "seats"]


def parse_bool(value):
    """Turn form text into a real boolean.

    bool(value) alone would make "false" and "0" True,
    because any non-empty string is truthy.
    """
    return str(value or "").strip().lower() in TRUE_VALUES


def not_found(message):
    return jsonify(error={"Not Found": message}), 404


# ---------- Routes ----------
@app.route("/")
def home():
    return render_template("index.html")


@app.route("/random")
def get_random_cafe():
    all_cafes = db.session.execute(db.select(Cafe)).scalars().all()
    if not all_cafes:  # random.choice([]) would raise IndexError on an empty database
        return not_found("There are no cafes in the database yet.")
    return jsonify(cafe=random.choice(all_cafes).to_dict())


@app.route("/all")
def get_all_cafes():
    all_cafes = db.session.execute(db.select(Cafe).order_by(Cafe.name)).scalars().all()
    return jsonify(cafes=[cafe.to_dict() for cafe in all_cafes])


@app.route("/search")
def get_cafe_at_location():
    query_location = request.args.get("loc", "").strip()
    if not query_location:
        return jsonify(error={"Bad Request": "Add a location, e.g. /search?loc=Peckham"}), 400
    # Compare lower-case on both sides so "peckham" finds "Peckham".
    cafes = db.session.execute(
        db.select(Cafe).where(func.lower(Cafe.location) == query_location.lower())
    ).scalars().all()
    if cafes:
        return jsonify(cafes=[cafe.to_dict() for cafe in cafes])
    return not_found("Sorry, we don't have a cafe at that location.")


# Test in Postman: POST -> Body -> x-www-form-urlencoded
@app.route("/add", methods=["POST"])
def post_new_cafe():
    # Reject missing fields with a 400 instead of failing the NOT NULL constraint.
    missing = [field for field in REQUIRED_FIELDS if not request.form.get(field)]
    if missing:
        return jsonify(error={"Bad Request": f"Missing required fields: {', '.join(missing)}"}), 400

    new_cafe = Cafe(
        name=request.form["name"],
        map_url=request.form["map_url"],
        img_url=request.form["img_url"],
        location=request.form["loc"],
        has_sockets=parse_bool(request.form.get("sockets")),
        has_toilet=parse_bool(request.form.get("toilet")),
        has_wifi=parse_bool(request.form.get("wifi")),
        can_take_calls=parse_bool(request.form.get("calls")),
        seats=request.form["seats"],
        coffee_price=request.form.get("coffee_price"),
    )
    db.session.add(new_cafe)
    try:
        db.session.commit()
    except IntegrityError:  # duplicate name (UNIQUE constraint)
        db.session.rollback()
        return jsonify(error={"Conflict": f"A cafe called '{new_cafe.name}' already exists."}), 409
    return jsonify(response={"success": "Successfully added the new cafe.", "id": new_cafe.id}), 201


# Example: PATCH http://127.0.0.1:5000/update-price/3?new_price=£5.67
@app.route("/update-price/<int:cafe_id>", methods=["PATCH"])
def patch_new_price(cafe_id):
    new_price = request.args.get("new_price")
    if not new_price:  # don't overwrite the price with null
        return jsonify(error={"Bad Request": "Add the new price, e.g. ?new_price=£3.00"}), 400
    cafe = db.session.get(Cafe, cafe_id)  # None if the id doesn't exist
    if cafe:
        cafe.coffee_price = new_price
        db.session.commit()
        return jsonify(response={"success": "Successfully updated the price."}), 200
    return not_found("Sorry a cafe with that id was not found in the database.")


# Example: DELETE http://127.0.0.1:5000/report-closed/3?api-key=TopSecretAPIKey
@app.route("/report-closed/<int:cafe_id>", methods=["DELETE"])
def delete_cafe(cafe_id):
    # Accept the key as a query parameter or as an "api-key" header.
    api_key = request.args.get("api-key") or request.headers.get("api-key")
    if api_key != API_KEY:
        return jsonify(error={"Forbidden": "Sorry, that's not allowed. Make sure you have the correct api_key."}), 403
    cafe = db.session.get(Cafe, cafe_id)
    if cafe:
        db.session.delete(cafe)
        db.session.commit()
        return jsonify(response={"success": "Successfully deleted the cafe from the database."}), 200
    return not_found("Sorry a cafe with that id was not found in the database.")


if __name__ == "__main__":
    app.run(debug=True)
