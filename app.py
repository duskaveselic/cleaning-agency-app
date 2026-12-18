from flask import Flask, render_template, request, redirect, url_for
from sqlalchemy import URL
from models import db, Klijenti
from werkzeug.security import generate_password_hash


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
    poruka = ""
    if request.method == "POST":
        ime = request.form.get("ime", "").strip()
        prezime = request.form.get("prezime", "").strip()
        telefon = request.form.get("telefon", "").strip()
        email = request.form.get("email", "").strip()
        lozinka = request.form.get("lozinka", "").strip()

        if not ime or not prezime or not telefon or not email or not lozinka:
                 greska = "Sva polja su obavezna."    

        else:
             postojeci_klijent = Klijenti.query.filter_by(email=email).first()
             if postojeci_klijent:
                  greska = "Klijent sa ovom mejl adresom već postoji."     
             else:
                  nova_lozinka = generate_password_hash(lozinka)

                  novi_klijent = Klijenti(
                       ime=ime,
                       prezime=prezime,
                       telefon=telefon,
                       email=email,
                       lozinka=nova_lozinka

                  )
                  db.session.add(novi_klijent)
                  db.session.commit()

                  poruka = "Uspesno ste se registrovali!"


    
    return render_template("registracija.html", greska=greska, poruka=poruka)



