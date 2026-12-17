from flask import Flask, render_template, request, redirect, url_for
from sqlalchemy import URL
from models import db


app = Flask(__name__)

app.config["SQLALCHEMY_DATABASE_URI"] = URL.create(
    "mysql+pymysql",
    username="agencija_user",
    password="cleaning_agency_jovana_duska",
    host="127.0.0.1",
    port=3306,
    database="agencija_ciscenje",
    query={"charset": "utf8mb4"},
)

db.init_app(app)


@app.route("/")
def pocetna():
    return render_template(
        "pocetna.html",
        naziv="Agencija za čišćenje",
        poruka="Dobro došli!"
    )


@app.route("/kontakt")
def kontakt():
    return render_template("kontakt.html")



