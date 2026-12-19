
from flask import Flask, render_template, request, redirect, url_for, session
from sqlalchemy import URL
from models import db, Klijenti, KorisnickiNalog, Usluge, Zaposleni
from werkzeug.security import generate_password_hash, check_password_hash
from decimal import Decimal, InvalidOperation


app = Flask(__name__)
app.secret_key = "promeni_ovaj_kljuc_kasnije"


app.config["SQLALCHEMY_DATABASE_URI"] = URL.create(
    "mysql+pymysql",
    username="root",
    password="",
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
            postojeci_klijent = KorisnickiNalog.query.filter_by(
                korisnicko_ime=email
            ).first()

            if postojeci_klijent:
                greska = "Nalog sa ovom mejl adresom već postoji."

            else:
                nova_lozinka = generate_password_hash(lozinka)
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
                    lozinka_naloga=nova_lozinka,
                    uloga="klijent",
                    sifra_klijenta=novi_klijent.sifra_klijenta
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
                    return redirect(url_for("stranica_klijenta"))

                elif nalog.uloga == "zaposleni":
                    session["sifra_zaposlenog"] = nalog.sifra_zaposlenog
                    return redirect(url_for("stranica_zaposleni"))

                elif nalog.uloga == "administrator":
                     session["sifra_zaposlenog"] = nalog.sifra_zaposlenog
                     return redirect(url_for("stranica_admin"))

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

@app.route("/admin")
def stranica_admin():
    if session.get("uloga") != "administrator":
        return redirect(url_for("login"))

    return render_template("stranica_admin.html")

@app.route("/profil/klijent", methods=["GET", "POST"])
def profil_klijent():
    if session.get("uloga") != "klijent":
        return redirect(url_for("login"))

    klijent = Klijenti.query.get(session["sifra_klijenta"])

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

        return redirect (url_for("stranica_klijenta.html"))    
    return render_template("profil.html", klijent=klijent)


@app.route("/profil/zaposleni", methods=["GET", "POST"])
def profil_zaposleni():
    if session.get("uloga") != "zaposleni":
        return redirect(url_for("login"))

    zaposleni = Zaposleni.query.get(session["sifra_zaposlenog"])
    nalog = KorisnickiNalog.query.filter_by(sifra_zaposlenog=zaposleni.sifra_zaposlenog).first()

    if request.method == "POST":
        ime = request.form.get("ime", "").strip()
        prezime = request.form.get("prezime", "").strip()
        telefon = request.form.get("telefon", "").strip()
        email = request.form.get("email", "").strip()
        status_zaposlenog = request.form.get("status_zaposlenog", "").strip()

        if not ime or not prezime or not telefon or not email or not status_zaposlenog:
             return render_template(
             "profil_zaposlenog.html",
              zaposleni=zaposleni,
              poruka="Sva polja moraju biti popunjena."
        )   

        zaposleni.ime = ime
        zaposleni.prezime = prezime
        zaposleni.telefon = telefon
        zaposleni.email = email
        zaposleni.status_zaposlenog = status_zaposlenog

        nalog.korisnicko_ime = email
        session["korisnicko_ime"] = email

        db.session.commit()

        return redirect (url_for("stranica_zaposleni"))
    
    return render_template("profil_zaposlenog.html", zaposleni=zaposleni)

@app.route("/profil/admin", methods=["GET", "POST"])
def profil_admin():
    if session.get("uloga") != "administrator":
        return redirect(url_for("login"))

    admin = Zaposleni.query.get(session["sifra_zaposlenog"])

    nalog = KorisnickiNalog.query.filter_by(
        sifra_zaposlenog=admin.sifra_zaposlenog
    ).first()

    if request.method == "POST":
        ime = request.form.get("ime", "").strip()
        prezime = request.form.get("prezime", "").strip()
        telefon = request.form.get("telefon", "").strip()
        email = request.form.get("email", "").strip()

        if not ime or not prezime or not telefon or not email:
            return render_template(
                "profil_admin.html",
                admin=admin,
                poruka="Sva polja moraju biti popunjena."
            )

        admin.ime = ime
        admin.prezime = prezime
        admin.telefon = telefon
        admin.email = email

        nalog.korisnicko_ime = email
        session["korisnicko_ime"] = email

        db.session.commit()

        return redirect(url_for("stranica_admin"))

    return render_template("profil_admin.html", admin=admin)


@app.route("/usluge")
def usluge():
    sve_usluge = db.session.scalars(db.select(Usluge)).all()

    return render_template(
        "usluge.html",
        usluge=sve_usluge
    ) 

@app.route("/usluge/dodaj", methods=["POST"])
def dodaj_uslugu():
    if session.get("uloga") != "administrator":
        return redirect(url_for("login"))

    naziv = request.form.get("naziv_usluge", "").strip()
    opis = request.form.get("opis_usluge", "").strip()
    cena = request.form.get("cena_usluge", "").strip()
    trajanje = request.form.get("trajanje_usluge", "").strip()

    if not naziv or not cena or not trajanje:
        return "Naziv, cena i trajanje moraju biti popunjeni.", 400

    try:
        cena = Decimal(cena)
        trajanje = int(trajanje)
    except (InvalidOperation, ValueError):
        return "Cena i trajanje moraju biti brojevi.", 400

    if cena < 0 or trajanje <= 0:
        return "Cena ne može biti negativna, a trajanje mora biti veće od nule.", 400

    nova_usluga = Usluge(
        naziv_usluge=naziv,
        opis_usluge=opis,
        cena_usluge=cena,
        trajanje_usluge=trajanje
    )

    db.session.add(nova_usluga)
    db.session.commit()

    return redirect(url_for("usluge"), code=303)   

