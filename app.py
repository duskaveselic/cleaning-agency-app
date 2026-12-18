
from flask import Flask, render_template, request, redirect, url_for, session
from sqlalchemy import URL
from models import db, Klijenti, Zaposleni, KorisnickiNalog
from werkzeug.security import generate_password_hash, check_password_hash


app = Flask(__name__)
app.secret_key = "promeni_ovaj_kljuc_kasnije"


app.config["SQLALCHEMY_DATABASE_URI"] = URL.create(
    "mysql+pymysql",
    username="agencija_user",
    password="TVOJA_LOZINKA_BAZE",
    host="127.0.0.1",
    port=3306,
    database="agencija_ciscenje",
    query={"charset": "utf8mb4"},
)

db.init_app(app)


# POCETNA STRANICA

@app.route("/")
def pocetna():
    return render_template(
        "pocetna.html",
        naziv="Agencija za čišćenje",
        poruka="Dobro došli!"
    )


# KONTAKT

@app.route("/kontakt")
def kontakt():
    return render_template("kontakt.html")


# REGISTRACIJA KLIJENTA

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

        else:
            postojeci_nalog = KorisnickiNalog.query.filter_by(
                korisnicko_ime=email
            ).first()

            if postojeci_nalog:
                greska = "Nalog sa ovom mejl adresom već postoji."

            else:
                novi_klijent = Klijenti(
                    ime=ime,
                    prezime=prezime,
                    telefon=telefon,
                    email=email
                )

                db.session.add(novi_klijent)
                db.session.flush()

                novi_nalog = KorisnickiNalog(
                    korisnicko_ime=email,
                    lozinka_naloga=generate_password_hash(lozinka),
                    uloga="klijent",
                    sifra_klijenta=novi_klijent.sifra_klijenta
                )

                db.session.add(novi_nalog)
                db.session.commit()

                return redirect(url_for("login"))

    return render_template("registracija.html", greska=greska)


# REGISTRACIJA ZAPOSLENOG

@app.route("/registracija-zaposlenog", methods=["GET", "POST"])
def registracija_zaposlenog():
    greska = ""

    if request.method == "POST":
        ime = request.form.get("ime", "").strip()
        prezime = request.form.get("prezime", "").strip()
        telefon = request.form.get("telefon", "").strip()
        email = request.form.get("email", "").strip()
        lozinka = request.form.get("lozinka", "").strip()
        nova_lozinka = generate_password_hash(lozinka)

        if not ime or not prezime or not telefon or not email or not lozinka:
            greska = "Sva polja su obavezna."

        else:
            postojeci_nalog = KorisnickiNalog.query.filter_by(
                korisnicko_ime=email
            ).first()

            if postojeci_nalog:
                greska = "Nalog sa ovom mejl adresom već postoji."

            else:
                novi_zaposleni = Zaposleni(
                    ime=ime,
                    prezime=prezime,
                    telefon=telefon,
                    email=email,
                    status_zaposlenog="aktivan"
                )

                db.session.add(novi_zaposleni)
                db.session.flush()

                novi_nalog = KorisnickiNalog(
                    korisnicko_ime=email,
                    lozinka_naloga=nova_lozinka,
                    uloga="zaposleni",
                    sifra_zaposlenog=novi_zaposleni.sifra_zaposlenog
                )

                db.session.add(novi_nalog)
                db.session.commit()

                return redirect(url_for("login"))

    return render_template("registracija.html", greska=greska)


# PRIJAVA

@app.route("/login", methods=["GET", "POST"])
def login():
    greska = ""

    if request.method == "POST":
        email = request.form.get("email", "").strip()
        lozinka = request.form.get("lozinka", "").strip()

        if not email or not lozinka:
            greska = "Unesite mejl adresu i lozinku."

        else:
            nalog = KorisnickiNalog.query.filter_by(
                korisnicko_ime=email
            ).first()

            if nalog is None or not check_password_hash(
                nalog.lozinka_naloga, lozinka
            ):
                greska = "Pogrešna mejl adresa ili lozinka."

            else:
                session.clear()

                session["korisnicko_ime"] = nalog.korisnicko_ime
                session["uloga"] = nalog.uloga

                if nalog.uloga == "klijent":
                    session["sifra_klijenta"] = nalog.sifra_klijenta

                elif nalog.uloga == "zaposleni":
                    session["sifra_zaposlenog"] = nalog.sifra_zaposlenog
                    return redirect(url_for("stranica_zaposleni"))

                elif nalog.uloga == "klijent":
                    return redirect(url_for("stranica_klijenta"))

    return render_template("login.html", greska=greska)


# ODJAVA

@app.route("/odjava")
def odjava():
    session.clear()
    return render_template("odjava.html")


# STRANICA KLIJENTA

@app.route("/stranica-klijenta")
def stranica_klijenta():
    if session.get("uloga") != "klijent":
        return redirect(url_for("login"))

    return render_template("stranica_klijenta.html")


# STRANICA ZAPOSLENOG

@app.route("/stranica-za-zaposlene")
def stranica_zaposleni():
    if session.get("uloga") != "zaposleni":
        return redirect(url_for("login"))

    return render_template("stranica_zaposleni.html")

@app.route("/profil", methods=["GET", "POST"])
def profil():
    if session.get("uloga") != "klijent":
        return redirect(url_for("login"))




    klijent = Klijenti.query.get(session["sifra_klijenta"])
    if klijent is None:
        return redirect(url_for("login"))

    nalog = KorisnickiNalog.query.filter_by(sifra_klijenta=klijent.sifra_klijenta).first()

    if request.method == "POST":
        ime = request.form.get("ime", "").strip()
        prezime = request.form.get("prezime", "").strip()
        telefon = request.form.get("telefon", "").strip()
        email = request.form.get("email", "").strip()

        if not ime or not prezime or not telefon or not email:
            return render_template(
                "profil.html",
                klijent=klijent,
                poruka="Sva polja moraju biti popunjena."
            )

        klijent.ime = ime
        klijent.prezime = prezime
        klijent.telefon = telefon
        klijent.email = email

        nalog.korisnicko_ime = email
        session["korisnicko_ime"] = email

        db.session.commit()

        return render_template(
            "profil.html",
            klijent=klijent,
            poruka="Podaci profila su uspesno izmenjeni."
        )

    return render_template("profil.html", klijent=klijent)
if __name__ == "__main__":
    app.run(debug=True)

