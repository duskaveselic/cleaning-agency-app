from flask import Flask, render_template, request, redirect, url_for
from sqlalchemy import URL
from models import db, Klijenti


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

@app.route("/registracija", methods=["GET", "POST"])
def registracija():
    greska = ""
    if request.method == "POST":
        ime = request.form.get("ime", "").strip()
        prezime = request.form.get("prezime", "").strip()
        telefon = request.form.get("telefon", "").strip()
        email = request.form.get("email", "").strip()
        lozinka = request.form.get("lozinka", "").strip()

        if not ime or not prezime or not telefon or not email or not lozinka:
                 greska = "Sva polja su obavezna."    

    
    return render_template("registracija.html", greska=greska)

if __name__ == "__main__":
    app.run(debug=True)

