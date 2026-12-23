from flask import Flask, render_template, request, redirect, url_for, session
from werkzeug.utils import secure_filename
import os
from sqlalchemy import URL
from models import db, Klijenti, KorisnickiNalog, Usluge, Zaposleni, StavkeRezervacije, Rezervacije, Prostor, KlijentProstor, IzvrsenjePosla, RasporedZaposlenih, ZahteviIzmenaRezervacije, StavkeZahtevaIzmene
from werkzeug.security import generate_password_hash, check_password_hash
from decimal import Decimal, InvalidOperation
from datetime import datetime, time, timedelta, date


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

# POCETNA

@app.route("/")
def pocetna():

    # Preuzimanje samo aktivnih usluga iz baze
    aktivne_usluge = db.session.scalars(
        db.select(Usluge).where(Usluge.aktivna == True)
    ).all()

    return render_template(
        "pocetna.html",
        naziv="Agencija za čišćenje",
        poruka="Dobro došli!",
        usluge=aktivne_usluge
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
            postojeci_klijent = Klijenti.query.filter_by(
                email=email
                ).first()
            
            postojeci_nalog = KorisnickiNalog.query.filter_by(
                korisnicko_ime=email
                ).first()

            if postojeci_klijent or postojeci_nalog:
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

            # Provera postojanja naloga i ispravnosti lozinke
            if nalog is None or not check_password_hash(
                nalog.lozinka_naloga, lozinka
            ):
                greska = "Pogrešna mejl adresa ili lozinka."

            # Provera povezanosti klijentskog naloga
            elif nalog.uloga == "klijent" and nalog.sifra_klijenta is None:
                greska = "Nalog nije pravilno povezan sa klijentom."

            # Provera povezanosti naloga zaposlenog ili administratora
            elif nalog.uloga in ["zaposleni", "administrator"] and nalog.sifra_zaposlenog is None:
                greska = "Nalog nije pravilno povezan sa zaposlenim."

            # Prijava klijenta
            elif nalog.uloga == "klijent":
                session.clear()
                session["korisnicko_ime"] = nalog.korisnicko_ime
                session["uloga"] = nalog.uloga
                session["sifra_klijenta"] = nalog.sifra_klijenta
                return redirect(url_for("stranica_klijenta"))

            # Prijava zaposlenog
            elif nalog.uloga == "zaposleni":
                session.clear()
                session["korisnicko_ime"] = nalog.korisnicko_ime
                session["uloga"] = nalog.uloga
                session["sifra_zaposlenog"] = nalog.sifra_zaposlenog
                return redirect(url_for("stranica_zaposleni"))

            # Prijava administratora
            elif nalog.uloga == "administrator":
                session.clear()
                session["korisnicko_ime"] = nalog.korisnicko_ime
                session["uloga"] = nalog.uloga
                session["sifra_zaposlenog"] = nalog.sifra_zaposlenog
                return redirect(url_for("stranica_admin"))

            else:
                greska = "Nepoznata uloga korisnika."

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

    # Preuzimanje prostora prijavljenog klijenta
    prostori = db.session.scalars(
        db.select(Prostor).join(
            KlijentProstor,
            Prostor.sifra_prostora == KlijentProstor.sifra_prostora
        ).where(
            KlijentProstor.sifra_klijenta == session.get("sifra_klijenta")
        )
    ).all()

    return render_template(
        "stranica_klijenta.html",
        prostori=prostori
    )

# STRANICA ZAPOSLENOG

@app.route("/stranica-za-zaposlene")
def stranica_zaposleni():
    if session.get("uloga") != "zaposleni":
        return redirect(url_for("login"))

    return render_template("stranica_zaposleni.html")


# RASPORED ZAPOSLENOG

@app.route("/zaposleni/moj-raspored")
def moj_raspored():
    if session.get("uloga") != "zaposleni":
        return redirect(url_for("login"))

    sifra_zaposlenog = session.get("sifra_zaposlenog")

    poslovi = db.session.scalars(
        db.select(IzvrsenjePosla)
        .join(
            RasporedZaposlenih,
            IzvrsenjePosla.sifra_posla == RasporedZaposlenih.sifra_posla
        )
        .join(
            Rezervacije,
            IzvrsenjePosla.sifra_rezervacije == Rezervacije.sifra_rezervacije
        )
        .where(
            RasporedZaposlenih.sifra_zaposlenog == sifra_zaposlenog,
            Rezervacije.status_rezervacije != "Otkazana"
        )
        .order_by(
            Rezervacije.datum_usluge.asc(),
            Rezervacije.vreme_usluge.asc()
        )
    ).all()

    termini = []

    for posao in poslovi:

        rezervacija = db.session.get(
            Rezervacije,
            posao.sifra_rezervacije
        )

        if not rezervacija:
            continue

        prostor = db.session.get(
            Prostor,
            rezervacija.sifra_prostora
        )

        stavke = db.session.scalars(
            db.select(StavkeRezervacije).where(
                StavkeRezervacije.sifra_rezervacije
                == rezervacija.sifra_rezervacije
            )
        ).all()

        usluge = []

        for stavka in stavke:
            usluga = db.session.get(
                Usluge,
                stavka.sifra_usluge
            )

            if usluga:
                usluge.append(usluga.naziv_usluge)

        termini.append({
            "datum": rezervacija.datum_usluge.strftime("%Y-%m-%d"),
            "vreme": str(rezervacija.vreme_usluge),
            "statusPosla": str(posao.status_izvrsenja),
            "statusRezervacije": str(rezervacija.status_rezervacije),
            "razlogOtkazivanja": rezervacija.razlog_otkazivanja,
            "adresa": (
                prostor.adresa_prostora if prostor
                else "Adresa nije dostupna"
            ),
            "tipProstora": (
                prostor.tip_prostora if prostor
                else ""
            ),
            "povrsina": (
                str(prostor.povrsina) if prostor
                else ""
            ),
            "usluge": usluge
        })

    return render_template(
        "moj_raspored.html",
        termini=termini
    )


@app.route("/admin")
def stranica_admin():
    if session.get("uloga") != "administrator":
        return redirect(url_for("login"))

    return render_template("stranica_admin.html")


# RASPORED ADMINISTRATORA

@app.route("/admin/raspored")
def admin_raspored():

    if session.get("uloga") != "administrator":
        return redirect(url_for("login"))

    # UZIMAMO SVE REZERVACIJE
    rezervacije = db.session.scalars(
        db.select(Rezervacije).order_by(
            Rezervacije.datum_usluge.asc(),
            Rezervacije.vreme_usluge.asc()
        )
    ).all()

    termini = []

    for rezervacija in rezervacije:

        # PRONALAZIMO POSAO ZA REZERVACIJU
        posao = db.session.scalars(
            db.select(IzvrsenjePosla).where(
                IzvrsenjePosla.sifra_rezervacije
                == rezervacija.sifra_rezervacije
            )
        ).first()

        zaposleni_lista = []
        status_posla = "Nije dodeljen"

        if posao:

            status_posla = str(posao.status_izvrsenja)

            # PRONALAZIMO SVE ZAPOSLENE DODELJENE TOM POSLU
            rasporedi = db.session.scalars(
                db.select(RasporedZaposlenih).where(
                    RasporedZaposlenih.sifra_posla
                    == posao.sifra_posla
                )
            ).all()

            for raspored in rasporedi:

                zaposleni = db.session.get(
                    Zaposleni,
                    raspored.sifra_zaposlenog
                )

                if zaposleni:
                    zaposleni_lista.append(
                        zaposleni.ime + " " + zaposleni.prezime
                    )

        # PRONALAZIMO PROSTOR
        prostor = db.session.get(
            Prostor,
            rezervacija.sifra_prostora
        )

        # PRONALAZIMO USLUGE
        stavke = db.session.scalars(
            db.select(StavkeRezervacije).where(
                StavkeRezervacije.sifra_rezervacije
                == rezervacija.sifra_rezervacije
            )
        ).all()

        usluge = []

        for stavka in stavke:

            usluga = db.session.get(
                Usluge,
                stavka.sifra_usluge
            )

            if usluga:
                usluge.append(usluga.naziv_usluge)

        termini.append({
            "datum": rezervacija.datum_usluge.strftime("%Y-%m-%d"),
            "vreme": str(rezervacija.vreme_usluge),
            "statusPosla": status_posla,
            "statusRezervacije": str(rezervacija.status_rezervacije),
            "zaposleni": zaposleni_lista,
            "adresa": (
                prostor.adresa_prostora if prostor
                else "Adresa nije dostupna"
            ),
            "tipProstora": (
                prostor.tip_prostora if prostor
                else ""
            ),
            "povrsina": (
                str(prostor.povrsina) if prostor
                else ""
            ),
            "usluge": usluge
        })

    return render_template(
        "admin_raspored.html",
        termini=termini
    )


# IZVRSENJE POSLOVA ADMINISTRATORA

@app.route("/admin/izvrsenje-poslova")
def admin_izvrsenje_poslova():

    if session.get("uloga") != "administrator":
        return redirect(url_for("login"))

    poslovi = db.session.scalars(
        db.select(IzvrsenjePosla).join(
            Rezervacije,
            IzvrsenjePosla.sifra_rezervacije
            == Rezervacije.sifra_rezervacije
        ).order_by(
            Rezervacije.datum_usluge.asc(),
            Rezervacije.vreme_usluge.asc()
        )
    ).all()

    podaci_poslova = []

    for posao in poslovi:

        # REZERVACIJA POVEZANA SA POSLOM
        rezervacija = db.session.get(
            Rezervacije,
            posao.sifra_rezervacije
        )

        if not rezervacija:
            continue

        # PROSTOR U KOME SE OBAVLJA USLUGA
        prostor = db.session.get(
            Prostor,
            rezervacija.sifra_prostora
        )

        # ZAPOSLENI DODELJENI POSLU
        rasporedi = db.session.scalars(
            db.select(RasporedZaposlenih).where(
                RasporedZaposlenih.sifra_posla
                == posao.sifra_posla
            )
        ).all()

        zaposleni_lista = []

        for raspored in rasporedi:

            zaposleni = db.session.get(
                Zaposleni,
                raspored.sifra_zaposlenog
            )

            if zaposleni:
                zaposleni_lista.append(
                    zaposleni.ime + " " + zaposleni.prezime
                )

        # USLUGE IZ REZERVACIJE
        stavke = db.session.scalars(
            db.select(StavkeRezervacije).where(
                StavkeRezervacije.sifra_rezervacije
                == rezervacija.sifra_rezervacije
            )
        ).all()

        usluge = []

        for stavka in stavke:

            usluga = db.session.get(
                Usluge,
                stavka.sifra_usluge
            )

            if usluga:
                usluge.append(usluga.naziv_usluge)

        podaci_poslova.append({
            "posao": posao,
            "rezervacija": rezervacija,
            "prostor": prostor,
            "zaposleni": zaposleni_lista,
            "usluge": usluge
        })

    return render_template(
        "admin_izvrsenje_poslova.html",
        poslovi=podaci_poslova
    )


# MOJI POSLOVI ZAPOSLENOG

@app.route("/zaposleni/moji-poslovi")
def moji_poslovi():

    if session.get("uloga") != "zaposleni":
        return redirect(url_for("login"))

    sifra_zaposlenog = session.get("sifra_zaposlenog")

    poslovi = db.session.scalars(
        db.select(IzvrsenjePosla)
        .join(
            RasporedZaposlenih,
            IzvrsenjePosla.sifra_posla == RasporedZaposlenih.sifra_posla
        )
        .join(
            Rezervacije,
            IzvrsenjePosla.sifra_rezervacije == Rezervacije.sifra_rezervacije
        )
        .where(
            RasporedZaposlenih.sifra_zaposlenog == sifra_zaposlenog
            )
            
        .order_by(Rezervacije.datum_usluge.asc())
    ).all()

    podaci_poslova = []

    for posao in poslovi:

        rezervacija = db.session.get(
            Rezervacije,
            posao.sifra_rezervacije
        )

        prostor = db.session.get(
            Prostor,
            rezervacija.sifra_prostora
        )

        stavke = db.session.scalars(
            db.select(StavkeRezervacije).where(
                StavkeRezervacije.sifra_rezervacije == rezervacija.sifra_rezervacije
            )
        ).all()

        usluge = []

        for stavka in stavke:
            usluga = db.session.get(
                Usluge,
                stavka.sifra_usluge
            )

            if usluga:
                usluge.append(usluga.naziv_usluge)

        podaci_poslova.append({
            "posao": posao,
            "rezervacija": rezervacija,
            "prostor": prostor,
            "usluge": usluge
        })

    return render_template(
        "moji_poslovi.html",
        poslovi=podaci_poslova
    )


# PROMENA STATUSA POSLA

@app.route("/zaposleni/promeni-status-posla/<int:sifra_posla>", methods=["POST"])
def promeni_status_posla(sifra_posla):

    if session.get("uloga") != "zaposleni":
        return redirect(url_for("login"))

    sifra_zaposlenog = session.get("sifra_zaposlenog")

    # Provera da li je posao dodeljen prijavljenom zaposlenom
    raspored = db.session.scalar(
        db.select(RasporedZaposlenih).where(
            RasporedZaposlenih.sifra_posla == sifra_posla,
            RasporedZaposlenih.sifra_zaposlenog == sifra_zaposlenog
        )
    )

    if not raspored:
        return redirect(url_for("moji_poslovi"))

    posao = db.session.get(IzvrsenjePosla, sifra_posla)

    if not posao:
        return redirect(url_for("moji_poslovi"))

    rezervacija = db.session.get(
        Rezervacije,
        posao.sifra_rezervacije
    )

    if not rezervacija or rezervacija.status_rezervacije == "Otkazana":
        return redirect(url_for("moji_poslovi"))

    akcija = request.form.get("akcija")

    # ZAPOSLENI POKREĆE POSAO
    if akcija == "pokreni" and posao.status_izvrsenja == "Dodeljen posao":

        posao.status_izvrsenja = "U toku"
        posao.datum_pocetka = date.today()

    # ZAPOSLENI ZAVRŠAVA POSAO
    elif akcija == "zavrsi" and posao.status_izvrsenja == "U toku":

        izvestaj = request.form.get("izvestaj_o_poslu", "").strip()

        if not izvestaj:
            return redirect(url_for("moji_poslovi"))

        posao.status_izvrsenja = "Završen"
        posao.datum_zavrsetka = date.today()
        posao.izvestaj_o_poslu = izvestaj

    db.session.commit()

    return redirect(url_for("moji_poslovi"))

# ISTORIJA POSLOVA ZAPOSLENOG

@app.route("/zaposleni/istorija-poslova")
def istorija_poslova():

    # Provera da li je korisnik prijavljeni zaposleni
    if session.get("uloga") != "zaposleni":
        return redirect(url_for("login"))

    # Šifra trenutno prijavljenog zaposlenog
    sifra_zaposlenog = session.get("sifra_zaposlenog")

    # Učitavanje završenih poslova dodeljenih zaposlenom
    poslovi = db.session.scalars(
        db.select(IzvrsenjePosla).join(
            RasporedZaposlenih,
            IzvrsenjePosla.sifra_posla ==
            RasporedZaposlenih.sifra_posla
        ).where(
            RasporedZaposlenih.sifra_zaposlenog == sifra_zaposlenog,
            IzvrsenjePosla.status_izvrsenja == "Završen"
        ).order_by(
            IzvrsenjePosla.datum_zavrsetka.desc()
        )
    ).all()

    # Priprema dodatnih podataka za svaki posao
    podaci_poslova = []

    for posao in poslovi:

        # Učitavanje rezervacije povezane sa poslom
        rezervacija = db.session.get(
            Rezervacije,
            posao.sifra_rezervacije
        )

        if rezervacija is None:
            continue

        # Učitavanje prostora na kome je posao obavljen
        prostor = db.session.get(
            Prostor,
            rezervacija.sifra_prostora
        )

        # Učitavanje usluga iz rezervacije
        usluge = db.session.scalars(
            db.select(Usluge).join(
                StavkeRezervacije,
                Usluge.sifra_usluge ==
                StavkeRezervacije.sifra_usluge
            ).where(
                StavkeRezervacije.sifra_rezervacije ==
                rezervacija.sifra_rezervacije
            )
        ).all()

        podaci_poslova.append({
            "posao": posao,
            "rezervacija": rezervacija,
            "prostor": prostor,
            "usluge": usluge
        })

    return render_template(
        "istorija_poslova.html",
        poslovi=podaci_poslova
    )



@app.route("/profil/klijent", methods=["GET", "POST"])
def profil_klijent():
    if session.get("uloga") != "klijent":
        return redirect(url_for("login"))

    klijent = Klijenti.query.get(session["sifra_klijenta"])
    nalog = KorisnickiNalog.query.filter_by(
        sifra_klijenta=klijent.sifra_klijenta
    ).first()

    if request.method == "POST":

        # PROMENA LOZINKE
        if request.form.get("akcija") == "promena_lozinke":
            trenutna = request.form.get("trenutna_lozinka", "")
            nova = request.form.get("nova_lozinka", "")
            potvrda = request.form.get("potvrda_lozinke", "")

            if not trenutna or not nova or not potvrda:
                poruka = "Popunite sva polja za promenu lozinke."

            elif not check_password_hash(nalog.lozinka_naloga, trenutna):
                poruka = "Trenutna lozinka nije ispravna."

            elif nova != potvrda:
                poruka = "Nova lozinka i potvrda se ne poklapaju."

            else:
                nalog.lozinka_naloga = generate_password_hash(nova)
                db.session.commit()
                poruka = "Lozinka je uspešno promenjena."

            return render_template("profil.html", klijent=klijent, poruka=poruka)

        # IZMENA LIČNIH PODATAKA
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

        return redirect(url_for("stranica_klijenta"))

    return render_template("profil.html", klijent=klijent)


@app.route("/profil/zaposleni", methods=["GET", "POST"])
def profil_zaposleni():
    if session.get("uloga") != "zaposleni":
        return redirect(url_for("login"))

    zaposleni = Zaposleni.query.get(session["sifra_zaposlenog"])
    nalog = KorisnickiNalog.query.filter_by(
        sifra_zaposlenog=zaposleni.sifra_zaposlenog
    ).first()

    if request.method == "POST":

        # PROMENA LOZINKE
        if request.form.get("akcija") == "promena_lozinke":
            trenutna = request.form.get("trenutna_lozinka", "")
            nova = request.form.get("nova_lozinka", "")
            potvrda = request.form.get("potvrda_lozinke", "")

            if not trenutna or not nova or not potvrda:
                poruka = "Popunite sva polja za promenu lozinke."

            elif not check_password_hash(nalog.lozinka_naloga, trenutna):
                poruka = "Trenutna lozinka nije ispravna."

            elif nova != potvrda:
                poruka = "Nova lozinka i potvrda se ne poklapaju."

            else:
                nalog.lozinka_naloga = generate_password_hash(nova)
                db.session.commit()
                poruka = "Lozinka je uspešno promenjena."

            return render_template(
                "profil.html",
                zaposleni=zaposleni,
                poruka=poruka
            )

        # IZMENA LIČNIH PODATAKA
        ime = request.form.get("ime", "").strip()
        prezime = request.form.get("prezime", "").strip()
        telefon = request.form.get("telefon", "").strip()
        email = request.form.get("email", "").strip()
        status_zaposlenog = request.form.get("status_zaposlenog", "").strip()

        if not ime or not prezime or not telefon or not email or not status_zaposlenog:
            return render_template(
                "profil.html",
                zaposleni=zaposleni,
                poruka="Sva polja moraju biti popunjena."
            )
        if status_zaposlenog not in ["Aktivan", "Neaktivan"]:
            return render_template(
                "profil.html",
                zaposleni=zaposleni,
                poruka="Izabrani status zaposlenog nije ispravan."
            )

        zaposleni.ime = ime
        zaposleni.prezime = prezime
        zaposleni.telefon = telefon
        zaposleni.email = email
        zaposleni.status_zaposlenog = status_zaposlenog

        nalog.korisnicko_ime = email
        session["korisnicko_ime"] = email

        db.session.commit()

        return redirect(url_for("stranica_zaposleni"))

    return render_template("profil.html", zaposleni=zaposleni)


@app.route("/profil/admin", methods=["GET", "POST"])
def profil_admin():
    if session.get("uloga") != "administrator":
        return redirect(url_for("login"))

    admin = Zaposleni.query.get(session["sifra_zaposlenog"])

    nalog = KorisnickiNalog.query.filter_by(
        sifra_zaposlenog=admin.sifra_zaposlenog
    ).first()

    if request.method == "POST":

        # PROMENA LOZINKE
        if request.form.get("akcija") == "promena_lozinke":
            trenutna = request.form.get("trenutna_lozinka", "")
            nova = request.form.get("nova_lozinka", "")
            potvrda = request.form.get("potvrda_lozinke", "")

            if not trenutna or not nova or not potvrda:
                poruka = "Popunite sva polja za promenu lozinke."

            elif not check_password_hash(nalog.lozinka_naloga, trenutna):
                poruka = "Trenutna lozinka nije ispravna."

            elif nova != potvrda:
                poruka = "Nova lozinka i potvrda se ne poklapaju."

            else:
                nalog.lozinka_naloga = generate_password_hash(nova)
                db.session.commit()
                poruka = "Lozinka je uspešno promenjena."

            return render_template(
                "profil.html",
                admin=admin,
                poruka=poruka
            )

        # IZMENA LIČNIH PODATAKA
        ime = request.form.get("ime", "").strip()
        prezime = request.form.get("prezime", "").strip()
        telefon = request.form.get("telefon", "").strip()
        email = request.form.get("email", "").strip()

        if not ime or not prezime or not telefon or not email:
            return render_template(
                "profil.html",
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

    return render_template("profil.html", admin=admin)


@app.route("/usluge/dodaj", methods=["POST"])
def dodaj_uslugu():
    if session.get("uloga") != "administrator":
        return redirect(url_for("login"))

    naziv = request.form.get("naziv_usluge", "").strip()
    opis = request.form.get("opis_usluge", "").strip()
    cena = request.form.get("cena_usluge", "").strip()
    trajanje = request.form.get("trajanje_usluge", "").strip()

    # Preuzimanje fotografije iz formulara
    slika = request.files.get("slika_usluge")
    naziv_slike = None

    if not naziv or not cena or not trajanje:
        return "Naziv, cena i trajanje moraju biti popunjeni.", 400

    try:
        cena = Decimal(cena)
        trajanje = int(trajanje)
    except (InvalidOperation, ValueError):
        return "Cena i trajanje moraju biti brojevi.", 400

    if cena < 0 or trajanje <= 0:
        return "Cena ne može biti negativna, a trajanje mora biti veće od nule.", 400

    # Provera i čuvanje fotografije
    if slika and slika.filename:
        dozvoljeni_formati = {"jpg", "jpeg", "png", "webp"}
        ekstenzija = slika.filename.rsplit(".", 1)[-1].lower()

        if "." not in slika.filename or ekstenzija not in dozvoljeni_formati:
            return "Dozvoljene su fotografije JPG, JPEG, PNG i WEBP formata.", 400

        naziv_slike = secure_filename(slika.filename)

        folder_slika = os.path.join(
            app.root_path, "static", "slike_usluga"
        )

        os.makedirs(folder_slika, exist_ok=True)

        putanja_slike = os.path.join(folder_slika, naziv_slike)
        slika.save(putanja_slike)

    nova_usluga = Usluge(
        naziv_usluge=naziv,
        opis_usluge=opis,
        cena_usluge=cena,
        trajanje_usluge=trajanje,
        slika_usluge=naziv_slike
    )

    db.session.add(nova_usluga)
    db.session.commit()

    return redirect(url_for("admin_usluge"), code=303)


# ADMINISTRATORSKO UPRAVLJANJE USLUGAMA

@app.route("/admin/usluge")
def admin_usluge():
    if session.get("uloga") != "administrator":
        return redirect(url_for("login"))

    sve_usluge = db.session.scalars(db.select(Usluge)).all()

    return render_template(
        "admin_usluge.html",
        usluge=sve_usluge
    )
 

@app.route("/admin/usluge/dodaj")
def dodaj_uslugu_stranica():
    if session.get("uloga") != "administrator":
        return redirect(url_for("login"))

    return render_template("dodaj_uslugu.html")

@app.route("/admin/usluge/izmeni/<int:sifra_usluge>", methods=["GET", "POST"])
def izmeni_uslugu_stranica(sifra_usluge):

    if session.get("uloga") != "administrator":
        return redirect(url_for("login"))

    usluga = Usluge.query.get_or_404(sifra_usluge)

    if request.method == "POST":

        naziv = request.form.get("naziv_usluge", "").strip()
        opis = request.form.get("opis_usluge", "").strip()
        cena = request.form.get("cena_usluge", "").strip()
        trajanje = request.form.get("trajanje_usluge", "").strip()

        slika = request.files.get("slika_usluge")

        if not naziv or not cena or not trajanje:
            return render_template(
                "izmeni_uslugu.html",
                usluga=usluga,
                poruka="Naziv, cena i trajanje moraju biti popunjeni."
            )

        try:
            cena = Decimal(cena)
            trajanje = int(trajanje)
        except (InvalidOperation, ValueError):
            return render_template(
                "izmeni_uslugu.html",
                usluga=usluga,
                poruka="Cena i trajanje moraju biti brojevi."
            )

        if cena < 0 or trajanje <= 0:
            return render_template(
                "izmeni_uslugu.html",
                usluga=usluga,
                poruka="Cena ne može biti negativna, a trajanje mora biti veće od nule."
            )

        # Izmena fotografije, ako je izabrana nova
        if slika and slika.filename:

            dozvoljeni_formati = {"jpg", "jpeg", "png", "webp"}
            ekstenzija = slika.filename.rsplit(".", 1)[-1].lower()

            if "." not in slika.filename or ekstenzija not in dozvoljeni_formati:
                return render_template(
                    "izmeni_uslugu.html",
                    usluga=usluga,
                    poruka="Dozvoljene su fotografije JPG, JPEG, PNG i WEBP formata."
                )

            naziv_slike = secure_filename(slika.filename)

            folder_slika = os.path.join(
                app.root_path, "static", "slike_usluga"
            )

            os.makedirs(folder_slika, exist_ok=True)

            putanja_slike = os.path.join(folder_slika, naziv_slike)
            slika.save(putanja_slike)

            usluga.slika_usluge = naziv_slike

        # Čuvanje izmenjenih podataka
        usluga.naziv_usluge = naziv
        usluga.opis_usluge = opis
        usluga.cena_usluge = cena
        usluga.trajanje_usluge = trajanje

        db.session.commit()

        return redirect(url_for("admin_usluge"))

    return render_template(
        "izmeni_uslugu.html",
        usluga=usluga
    )


@app.route("/admin/usluge/deaktiviraj/<int:sifra_usluge>", methods=["POST"])
def deaktiviraj_uslugu(sifra_usluge):

    if session.get("uloga") != "administrator":
        return redirect(url_for("login"))

    usluga = Usluge.query.get_or_404(sifra_usluge)

    # Pronalazimo povezane stavke rezervacija
    stavke = StavkeRezervacije.query.filter_by(
        sifra_usluge=sifra_usluge
    ).all()

    # Menjamo status svih povezanih rezervacija
    for stavka in stavke:
        rezervacija = db.session.get(
            Rezervacije,
            stavka.sifra_rezervacije
        )

        if rezervacija:
            rezervacija.status_rezervacije = "Otkazana"
            rezervacija.razlog_otkazivanja = "usluga_nedostupna"

    # Deaktiviramo uslugu
    usluga.aktivna = False

    # Čuvamo sve promene
    db.session.commit()

    return redirect(url_for("admin_usluge"))


@app.route("/admin/usluge/aktiviraj/<int:sifra_usluge>", methods=["POST"])
def aktiviraj_uslugu(sifra_usluge):

    # Provera da li je korisnik administrator
    if session.get("uloga") != "administrator":
        return redirect(url_for("login"))

    # Pronalazimo uslugu
    usluga = Usluge.query.get_or_404(sifra_usluge)

    # Ponovo aktiviramo uslugu
    usluga.aktivna = True

    db.session.commit()

    return redirect(url_for("admin_usluge"))


@app.route("/admin/usluge/trajno-obrisi/<int:sifra_usluge>", methods=["POST"])
def trajno_obrisi_uslugu(sifra_usluge):

    if session.get("uloga") != "administrator":
        return redirect(url_for("login"))

    usluga = Usluge.query.get_or_404(sifra_usluge)

    # Pronalazimo povezane stavke rezervacija
    stavke = StavkeRezervacije.query.filter_by(
        sifra_usluge=sifra_usluge
    ).all()

    # Menjamo status povezanih rezervacija
    for stavka in stavke:
        rezervacija = db.session.get(
            Rezervacije,
            stavka.sifra_rezervacije
        )

        if rezervacija:
            rezervacija.status_rezervacije = "Otkazana"
            rezervacija.razlog_otkazivanja = "usluga_nedostupna"

    # Brišemo povezane stavke rezervacija
    for stavka in stavke:
        db.session.delete(stavka)

    # Trajno brišemo uslugu
    db.session.delete(usluga)

    # Čuvamo sve promene
    db.session.commit()

    return redirect(url_for("admin_usluge"))


@app.route("/admin/rezervacije")
def admin_rezervacije():

    if session.get("uloga") != "administrator":
        return redirect(url_for("login"))

    sve_rezervacije = Rezervacije.query.order_by(
        Rezervacije.datum_rezervacije.desc(),
        Rezervacije.sifra_rezervacije.desc()
    ).all()

    # Učitavanje aktivnih zaposlenih koji imaju ulogu zaposleni
    aktivni_zaposleni = (
        Zaposleni.query
        .join(
            KorisnickiNalog,
            Zaposleni.sifra_zaposlenog == KorisnickiNalog.sifra_zaposlenog
        )
        .filter(
            Zaposleni.status_zaposlenog == "Aktivan",
            KorisnickiNalog.uloga == "zaposleni"
        )
        .order_by(
            Zaposleni.prezime,
            Zaposleni.ime
        )
        .all()
    )

    podaci_rezervacija = []

    for rezervacija in sve_rezervacije:

        klijent = db.session.get(
            Klijenti,
            rezervacija.sifra_klijenta
        )

        prostor = db.session.get(
            Prostor,
            rezervacija.sifra_prostora
        )

        usluge = db.session.scalars(
            db.select(Usluge).join(
                StavkeRezervacije,
                Usluge.sifra_usluge == StavkeRezervacije.sifra_usluge
            ).where(
                StavkeRezervacije.sifra_rezervacije ==
                rezervacija.sifra_rezervacije
            )
        ).all()

        # Pronalaženje posla za rezervaciju
        posao = IzvrsenjePosla.query.filter_by(
            sifra_rezervacije=rezervacija.sifra_rezervacije
        ).first()

        dodeljeni_zaposleni = []

        if posao is not None:

            dodeljeni_zaposleni = db.session.scalars(
                db.select(Zaposleni).join(
                    RasporedZaposlenih,
                    Zaposleni.sifra_zaposlenog ==
                    RasporedZaposlenih.sifra_zaposlenog
                ).where(
                    RasporedZaposlenih.sifra_posla == posao.sifra_posla
                )
            ).all()

        podaci_rezervacija.append({
            "rezervacija": rezervacija,
            "klijent": klijent,
            "prostor": prostor,
            "usluge": usluge,
            "posao": posao,
            "dodeljeni_zaposleni": dodeljeni_zaposleni
        })

            # Učitavanje zahteva za izmenu koji čekaju odluku administratora
    svi_zahtevi = ZahteviIzmenaRezervacije.query.filter_by(
        status_zahteva="Na čekanju"
    ).all()

    podaci_zahteva = []

    for zahtev in svi_zahtevi:

        rezervacija = db.session.get(
            Rezervacije,
            zahtev.sifra_rezervacije
        )

        # Provera da li rezervacija povezana sa zahtevom postoji
        if rezervacija is None:
            print(
                f"UPOZORENJE: Zahtev {zahtev.sifra_zahteva} "
                f"povezan je sa nepostojećom rezervacijom "
                f"{zahtev.sifra_rezervacije}."
            )
            continue

        klijent = db.session.get(
            Klijenti,
            rezervacija.sifra_klijenta
        )

        prostor = db.session.get(
            Prostor,
            rezervacija.sifra_prostora
        )

        # Učitavanje usluga koje je klijent izabrao u zahtevu
        nove_usluge = db.session.scalars(
            db.select(Usluge).join(
                StavkeZahtevaIzmene,
                Usluge.sifra_usluge ==
                StavkeZahtevaIzmene.sifra_usluge
            ).where(
                StavkeZahtevaIzmene.sifra_zahteva ==
                zahtev.sifra_zahteva
            )
        ).all()

        podaci_zahteva.append({
            "zahtev": zahtev,
            "rezervacija": rezervacija,
            "klijent": klijent,
            "prostor": prostor,
            "nove_usluge": nove_usluge
        })

    return render_template(
        "admin_rezervacije.html",
        rezervacije=podaci_rezervacija,
        zaposleni=aktivni_zaposleni,
        zahtevi_izmena=podaci_zahteva
    )



# ODOBRAVANJE REZERVACIJE

@app.route(
    "/admin/rezervacije/odobri/<int:sifra_rezervacije>",
    methods=["POST"]
)
def odobri_rezervaciju(sifra_rezervacije):

    if session.get("uloga") != "administrator":
        return redirect(url_for("login"))

    rezervacija = Rezervacije.query.get_or_404(sifra_rezervacije)

    # Dozvoljeno je odobravanje samo rezervacija na čekanju
    if rezervacija.status_rezervacije != "Na čekanju":
        return redirect(url_for("admin_rezervacije"))

    try:
        # Provera da li za rezervaciju već postoji posao
        postojeci_posao = IzvrsenjePosla.query.filter_by(
            sifra_rezervacije=sifra_rezervacije
        ).first()

        # Kreiranje posla samo ako već ne postoji
        if postojeci_posao is None:

            novi_posao = IzvrsenjePosla(
                sifra_rezervacije=sifra_rezervacije,
                datum_dodele=date.today(),
                datum_pocetka=None,
                datum_zavrsetka=None,
                status_izvrsenja="Dodeljen posao",
                izvestaj_o_poslu=None
            )

            db.session.add(novi_posao)

        rezervacija.status_rezervacije = "Odobrena"

        db.session.commit()

    except Exception:
        db.session.rollback()
        raise

    return redirect(url_for("admin_rezervacije"))


# ODBIJANJE REZERVACIJE

@app.route(
    "/admin/rezervacije/odbij/<int:sifra_rezervacije>",
    methods=["POST"]
)
def odbij_rezervaciju(sifra_rezervacije):

    if session.get("uloga") != "administrator":
        return redirect(url_for("login"))

    rezervacija = Rezervacije.query.get_or_404(sifra_rezervacije)

    # Dozvoljeno je odbijanje samo rezervacija na čekanju
    if rezervacija.status_rezervacije != "Na čekanju":
        return redirect(url_for("admin_rezervacije"))

    rezervacija.status_rezervacije = "Odbijena"

    db.session.commit()

    return redirect(url_for("admin_rezervacije"))

# ODOBRAVANJE ZAHTEVA ZA IZMENU REZERVACIJE

@app.route(
    "/admin/zahtevi-izmena/odobri/<int:sifra_zahteva>",
    methods=["POST"]
)
def odobri_zahtev_izmenu(sifra_zahteva):

    if session.get("uloga") != "administrator":
        return redirect(url_for("login"))

    zahtev = ZahteviIzmenaRezervacije.query.get_or_404(
        sifra_zahteva
    )

    # Dozvoljeno je odobravanje samo zahteva na čekanju
    if zahtev.status_zahteva != "Na čekanju":
        return redirect(url_for("admin_rezervacije"))

    rezervacija = db.session.get(
        Rezervacije,
        zahtev.sifra_rezervacije
    )

    if rezervacija is None:
        return redirect(url_for("admin_rezervacije"))

    try:
        # Učitavanje usluga iz zahteva
        stavke_zahteva = db.session.scalars(
            db.select(StavkeZahtevaIzmene).where(
                StavkeZahtevaIzmene.sifra_zahteva == sifra_zahteva
            )
        ).all()

        izabrane_usluge = []

        for stavka in stavke_zahteva:
            usluga = db.session.get(
                Usluge,
                stavka.sifra_usluge
            )

            if usluga is None or not usluga.aktivna:
                db.session.rollback()
                return redirect(url_for("admin_rezervacije"))

            izabrane_usluge.append(usluga)

        # Provera da li je izabrana bar jedna usluga
        if not izabrane_usluge:
            db.session.rollback()
            return redirect(url_for("admin_rezervacije"))

        # Ukupno trajanje novih usluga
        ukupno_trajanje = sum(
            usluga.trajanje_usluge for usluga in izabrane_usluge
        )

        # Novi datum i vreme iz zahteva
        novi_datum = zahtev.datum_usluge
        novo_vreme = zahtev.vreme_usluge

        # Provera radnog vremena od 08:00 do 18:00
        pocetak_termina = datetime.combine(
            novi_datum,
            novo_vreme
        )

        kraj_termina = pocetak_termina + timedelta(
            minutes=ukupno_trajanje
        )

        pocetak_radnog_vremena = datetime.combine(
            novi_datum,
            time(8, 0)
        )

        kraj_radnog_vremena = datetime.combine(
            novi_datum,
            time(18, 0)
        )

        if (
            pocetak_termina < pocetak_radnog_vremena
            or kraj_termina > kraj_radnog_vremena
        ):
            db.session.rollback()
            return redirect(url_for("admin_rezervacije"))

        # Brisanje prethodnih usluga rezervacije
        stare_stavke = db.session.scalars(
            db.select(StavkeRezervacije).where(
                StavkeRezervacije.sifra_rezervacije ==
                rezervacija.sifra_rezervacije
            )
        ).all()

        for stavka in stare_stavke:
            db.session.delete(stavka)

        # Ažuriranje termina rezervacije
        rezervacija.datum_usluge = novi_datum
        rezervacija.vreme_usluge = novo_vreme
        rezervacija.izmenjena = True

        # Dodavanje novih usluga rezervaciji
        for usluga in izabrane_usluge:
            nova_stavka = StavkeRezervacije(
                sifra_rezervacije=rezervacija.sifra_rezervacije,
                sifra_usluge=usluga.sifra_usluge
            )

            db.session.add(nova_stavka)

        # Promena statusa zahteva
        zahtev.status_zahteva = "Odobren"

        db.session.commit()

    except Exception:
        db.session.rollback()
        raise

    return redirect(url_for("admin_rezervacije"))


# ODBIJANJE ZAHTEVA ZA IZMENU REZERVACIJE

@app.route(
    "/admin/zahtevi-izmena/odbij/<int:sifra_zahteva>",
    methods=["POST"]
)
def odbij_zahtev_izmenu(sifra_zahteva):

    if session.get("uloga") != "administrator":
        return redirect(url_for("login"))

    zahtev = ZahteviIzmenaRezervacije.query.get_or_404(
        sifra_zahteva
    )

    # Dozvoljeno je odbijanje samo zahteva na čekanju
    if zahtev.status_zahteva != "Na čekanju":
        return redirect(url_for("admin_rezervacije"))

    zahtev.status_zahteva = "Odbijen"

    db.session.commit()

    return redirect(url_for("admin_rezervacije"))



# DODELA ZAPOSLENIH NA POSAO

@app.route(
    "/admin/rezervacije/dodeli-zaposlene/<int:sifra_rezervacije>",
    methods=["POST"]
)
def dodeli_zaposlene(sifra_rezervacije):

    if session.get("uloga") != "administrator":
        return redirect(url_for("login"))

    rezervacija = Rezervacije.query.get_or_404(sifra_rezervacije)

    # Zaposleni se mogu dodeliti samo odobrenoj rezervaciji
    if rezervacija.status_rezervacije != "Odobrena":
        return redirect(url_for("admin_rezervacije"))

    # Pronalazak posla povezanog sa rezervacijom
    posao = IzvrsenjePosla.query.filter_by(
        sifra_rezervacije=sifra_rezervacije
    ).first()

    if posao is None:
        return redirect(url_for("admin_rezervacije"))

    # Preuzimanje izabranih zaposlenih iz formulara
    izabrane_sifre = request.form.getlist("zaposleni_ids")

    try:
        izabrane_sifre = list(set(int(sifra) for sifra in izabrane_sifre))
    except ValueError:
        return redirect(url_for("admin_rezervacije"))

    # Učitavanje aktivnih zaposlenih sa odgovarajućom ulogom
    aktivni_zaposleni = db.session.scalars(
        db.select(Zaposleni)
        .join(
            KorisnickiNalog,
            Zaposleni.sifra_zaposlenog == KorisnickiNalog.sifra_zaposlenog
        )
        .where(
            Zaposleni.status_zaposlenog == "Aktivan",
            KorisnickiNalog.uloga == "zaposleni",
            Zaposleni.sifra_zaposlenog.in_(izabrane_sifre)
        )
    ).all()

   
    # Provera da li su svi izabrani zaposleni aktivni i postojeći
    if len(aktivni_zaposleni) != len(izabrane_sifre):
        return redirect(url_for("admin_rezervacije"))

    try:
        # Uklanjanje prethodnog rasporeda za ovaj posao
        prethodni_raspored = RasporedZaposlenih.query.filter_by(
            sifra_posla=posao.sifra_posla
        ).all()

        for raspored in prethodni_raspored:
            db.session.delete(raspored)

        # Dodavanje novih zaposlenih
        for zaposleni in aktivni_zaposleni:

            novi_raspored = RasporedZaposlenih(
                sifra_posla=posao.sifra_posla,
                sifra_zaposlenog=zaposleni.sifra_zaposlenog
            )

            db.session.add(novi_raspored)

        db.session.commit()

    except Exception:
        db.session.rollback()
        raise

    return redirect(url_for("admin_rezervacije"))




# ADMINISTRATORSKO UPRAVLJANJE ZAPOSLENIMA

# PREGLED ZAPOSLENIH

@app.route("/admin/zaposleni")
def admin_zaposleni():

    if session.get("uloga") != "administrator":
        return redirect(url_for("login"))

    zaposleni_lista = (
        Zaposleni.query
        .join(
            KorisnickiNalog,
            Zaposleni.sifra_zaposlenog
            == KorisnickiNalog.sifra_zaposlenog
        )
        .filter(
            KorisnickiNalog.uloga == "zaposleni"
        )
        .order_by(
            Zaposleni.prezime,
            Zaposleni.ime
        )
        .all()
    )

    # Proveravamo da li je izabran zaposleni za izmenu
    sifra_za_izmenu = request.args.get("izmeni", type=int)

    zaposleni_za_izmenu = None

    if sifra_za_izmenu:
        zaposleni_za_izmenu = (
            Zaposleni.query
            .join(
                KorisnickiNalog,
                Zaposleni.sifra_zaposlenog
                == KorisnickiNalog.sifra_zaposlenog
            )
            .filter(
                Zaposleni.sifra_zaposlenog == sifra_za_izmenu,
                KorisnickiNalog.uloga == "zaposleni"
            )
            .first()
        )

    return render_template(
        "admin_zaposleni.html",
        zaposleni=zaposleni_lista,
        zaposleni_za_izmenu=zaposleni_za_izmenu,
        greska="",
        uspeh=""
    )

# DODAVANJE ZAPOSLENOG I KREIRANJE NALOGA

@app.route("/admin/zaposleni/dodaj", methods=["POST"])
def dodaj_zaposlenog():

    if session.get("uloga") != "administrator":
        return redirect(url_for("login"))

    ime = request.form.get("ime", "").strip()
    prezime = request.form.get("prezime", "").strip()
    telefon = request.form.get("telefon", "").strip()
    email = request.form.get("email", "").strip().lower()
    status_zaposlenog = request.form.get("status_zaposlenog", "").strip()
    lozinka = request.form.get("lozinka", "").strip()

    greska = ""

    # Provera obaveznih polja
    if not ime or not prezime or not telefon or not email or not lozinka:
        greska = "Sva polja moraju biti popunjena."

    elif "@" not in email:
        greska = "Unesite ispravnu mejl adresu."

    elif len(lozinka) < 8:
        greska = "Lozinka mora imati najmanje 8 karaktera."

    elif status_zaposlenog not in ["Aktivan", "Neaktivan"]:
        greska = "Izaberite ispravan status zaposlenog."

    else:
        # Provera da li mejl već postoji u korisničkim nalozima
        postojeci_nalog = KorisnickiNalog.query.filter_by(
            korisnicko_ime=email
        ).first()

        # Provera da li mejl već postoji kod klijenta
        postojeci_klijent = Klijenti.query.filter_by(
            email=email
        ).first()

        # Provera da li mejl već postoji kod zaposlenog
        postojeci_zaposleni = Zaposleni.query.filter_by(
            email=email
        ).first()

        if postojeci_nalog or postojeci_klijent or postojeci_zaposleni:
            greska = "Nalog sa ovom mejl adresom već postoji."

    # Ako postoji greška, ponovo prikazujemo stranicu
    if greska:

        zaposleni_lista = Zaposleni.query.order_by(
            Zaposleni.prezime,
            Zaposleni.ime
        ).all()

        return render_template(
            "admin_zaposleni.html",
            zaposleni=zaposleni_lista,
            greska=greska,
            uspeh=""
        )

    # Kreiranje novog zaposlenog
    novi_zaposleni = Zaposleni(
        ime=ime,
        prezime=prezime,
        telefon=telefon,
        email=email,
        status_zaposlenog=status_zaposlenog
    )

    db.session.add(novi_zaposleni)

    # Čuvanje zaposlenog da bi baza dodelila njegovu šifru
    db.session.flush()

    # Heširanje početne lozinke
    hesirana_lozinka = generate_password_hash(lozinka)

    # Kreiranje korisničkog naloga zaposlenog
    novi_nalog = KorisnickiNalog(
        korisnicko_ime=email,
        lozinka_naloga=hesirana_lozinka,
        uloga="zaposleni",
        sifra_zaposlenog=novi_zaposleni.sifra_zaposlenog
    )

    db.session.add(novi_nalog)

    # Čuvanje zaposlenog i njegovog naloga u bazi
    db.session.commit()

    # Ponovno učitavanje liste zaposlenih
    zaposleni_lista = (
    Zaposleni.query
    .join(
        KorisnickiNalog,
        Zaposleni.sifra_zaposlenog == KorisnickiNalog.sifra_zaposlenog
    )
    .filter(KorisnickiNalog.uloga == "zaposleni")
    .order_by(Zaposleni.prezime, Zaposleni.ime)
    .all()
)

    return render_template(
        "admin_zaposleni.html",
        zaposleni=zaposleni_lista,
        greska="",
        uspeh="Zaposleni je uspešno dodat i korisnički nalog je kreiran."
    )

# ČUVANJE IZMENA PODATAKA ZAPOSLENOG

@app.route("/admin/zaposleni/izmeni/<int:sifra_zaposlenog>", methods=["POST"])
def sacuvaj_izmenu_zaposlenog(sifra_zaposlenog):

    if session.get("uloga") != "administrator":
        return redirect(url_for("login"))

    # Pronalazimo zaposlenog
    zaposleni_osoba = (
        Zaposleni.query
        .join(
            KorisnickiNalog,
            Zaposleni.sifra_zaposlenog
            == KorisnickiNalog.sifra_zaposlenog
        )
        .filter(
            Zaposleni.sifra_zaposlenog == sifra_zaposlenog,
            KorisnickiNalog.uloga == "zaposleni"
        )
        .first()
    )

    if not zaposleni_osoba:
        return redirect(url_for("admin_zaposleni"))

    # Preuzimanje podataka iz forme
    ime = request.form.get("ime", "").strip()
    prezime = request.form.get("prezime", "").strip()
    telefon = request.form.get("telefon", "").strip()
    email = request.form.get("email", "").strip().lower()
    status_zaposlenog = request.form.get("status_zaposlenog", "").strip()

    greska = ""

    # Provera obaveznih polja
    if not ime or not prezime or not telefon or not email:
        greska = "Sva polja moraju biti popunjena."

    elif "@" not in email:
        greska = "Unesite ispravnu mejl adresu."

    elif status_zaposlenog not in ["Aktivan", "Neaktivan"]:
        greska = "Izaberite ispravan status zaposlenog."

    # Provera da li mejl već koristi neki drugi nalog
    if not greska:

        postojeci_nalog = KorisnickiNalog.query.filter(
            KorisnickiNalog.korisnicko_ime == email,
            KorisnickiNalog.sifra_zaposlenog != sifra_zaposlenog
        ).first()

        postojeci_klijent = Klijenti.query.filter_by(
            email=email
        ).first()

        postojeci_zaposleni = Zaposleni.query.filter(
            Zaposleni.email == email,
            Zaposleni.sifra_zaposlenog != sifra_zaposlenog
        ).first()

        if postojeci_nalog or postojeci_klijent or postojeci_zaposleni:
            greska = "Nalog sa ovom mejl adresom već postoji."

    # Ako postoji greška, ponovo prikazujemo formu
    if greska:

        zaposleni_lista = (
            Zaposleni.query
            .join(
                KorisnickiNalog,
                Zaposleni.sifra_zaposlenog
                == KorisnickiNalog.sifra_zaposlenog
            )
            .filter(KorisnickiNalog.uloga == "zaposleni")
            .order_by(Zaposleni.prezime, Zaposleni.ime)
            .all()
        )

        return render_template(
            "admin_zaposleni.html",
            zaposleni=zaposleni_lista,
            zaposleni_za_izmenu=zaposleni_osoba,
            greska=greska,
            uspeh=""
        )

    # Izmena podataka zaposlenog
    zaposleni_osoba.ime = ime
    zaposleni_osoba.prezime = prezime
    zaposleni_osoba.telefon = telefon
    zaposleni_osoba.email = email
    zaposleni_osoba.status_zaposlenog = status_zaposlenog

    # Ažuriranje korisničkog imena za prijavu
    nalog = KorisnickiNalog.query.filter_by(
        sifra_zaposlenog=sifra_zaposlenog,
        uloga="zaposleni"
    ).first()

    if nalog:
        nalog.korisnicko_ime = email

    db.session.commit()

    return redirect(url_for("admin_zaposleni"))

# KREIRANJE REZERVACIJE

@app.route("/rezervacija", methods=["GET", "POST"])
def rezervacija():

    # Provera da li je korisnik prijavljeni klijent
    if session.get("uloga") != "klijent":
        return redirect(url_for("login"))

    # Šifra trenutno prijavljenog klijenta
    sifra_klijenta = session.get("sifra_klijenta")

    # Učitavanje prostora koji pripadaju klijentu
    prostori = db.session.scalars(
        db.select(Prostor).join(
            KlijentProstor,
            Prostor.sifra_prostora == KlijentProstor.sifra_prostora
        ).where(
            KlijentProstor.sifra_klijenta == sifra_klijenta
        )
    ).all()

    # Učitavanje aktivnih usluga
    usluge = db.session.scalars(
        db.select(Usluge).where(Usluge.aktivna == True)
    ).all()

    if request.method == "POST":
        print("POST ZAHTEV JE PRIMLJEN")
        print("PODACI FORME:", request.form.to_dict())
        print("IZABRANE USLUGE:", request.form.getlist("usluge"))
        print("DATUM:", request.form.get("datum_usluge"))
        print("IZBOR PROSTORA:", request.form.get("izbor_prostora"))

        # Preuzimanje izabranih usluga
        izabrane_sifre = request.form.getlist("usluge")

        if not izabrane_sifre:
            return render_template(
            "rezervacija.html",
            usluge=usluge,
            greska="Morate izabrati bar jednu uslugu."
    )

        # Provera da li je ista usluga izabrana više puta
        if len(izabrane_sifre) != len(set(izabrane_sifre)):
            return render_template(
            "rezervacija.html",
            usluge=usluge,
            prostori=prostori,
            greska="Ista usluga ne može biti izabrana više puta."
    )

        # Provera da li su šifre usluga ispravni brojevi
        try:
            izabrane_sifre = [int(sifra) for sifra in izabrane_sifre]
        except ValueError:
            return render_template(
                "rezervacija.html",
                usluge=usluge,
                prostori=prostori,
                greska="Izabrane usluge nisu ispravne."
            )

        # Učitavanje izabranih aktivnih usluga iz baze
        izabrane_usluge = db.session.scalars(
            db.select(Usluge).where(
                Usluge.sifra_usluge.in_(izabrane_sifre),
                Usluge.aktivna == True
            )
        ).all()

        # Provera da li su sve izabrane usluge dostupne
        if len(izabrane_usluge) != len(izabrane_sifre):
            return render_template(
                "rezervacija.html",
                usluge=usluge,
                prostori=prostori,
                greska="Neka od izabranih usluga nije dostupna."
            )
        
        # Preuzimanje izabranog datuma
        datum_unosa = request.form.get("datum_usluge", "").strip()
        try:
            datum_usluge = datetime.strptime(
                datum_unosa, "%Y-%m-%d"
            ).date()
        except ValueError:
            return render_template(
                "rezervacija.html",
                usluge=usluge,
                prostori=prostori,
                greska="Unesite ispravan datum."
            )   

        # Provera izbora prostora
        izbor_prostora = request.form.get("izbor_prostora")

        if izbor_prostora == "postojeci":

            # Preuzimanje šifre postojećeg prostora
            try:
                sifra_prostora = int(request.form.get("sifra_prostora"))
            except (ValueError, TypeError):
                return render_template(
                    "rezervacija.html",
                    usluge=usluge,
                    prostori=prostori,
                    greska="Izaberite ispravan prostor."
                )

            # Provera da li prostor pripada prijavljenom klijentu
            izabrani_prostor = db.session.scalar(
                db.select(Prostor).join(
                    KlijentProstor,
                    Prostor.sifra_prostora == KlijentProstor.sifra_prostora
                ).where(
                    KlijentProstor.sifra_klijenta == sifra_klijenta,
                    Prostor.sifra_prostora == sifra_prostora
                )
            )

            if izabrani_prostor is None:
                return render_template(
                    "rezervacija.html",
                    usluge=usluge,
                    prostori=prostori,
                    greska="Izabrani prostor ne postoji ili ne pripada vašem nalogu."
                )

            novi_prostor = None

        elif izbor_prostora == "novi":

            # Preuzimanje podataka o novom prostoru
            adresa = request.form.get("adresa_prostora", "").strip()
            povrsina = request.form.get("povrsina", "").strip()
            tip = request.form.get("tip_prostora", "").strip()

            # Provera obaveznih polja
            if not adresa or not povrsina or not tip:
                return render_template(
                    "rezervacija.html",
                    usluge=usluge,
                    prostori=prostori,
                    greska="Popunite sve podatke o prostoru."
                )

            # Provera površine
            try:
                povrsina = float(povrsina)

                if povrsina <= 0:
                    raise ValueError

            except ValueError:
                return render_template(
                    "rezervacija.html",
                    usluge=usluge,
                    prostori=prostori,
                    greska="Površina mora biti broj veći od nule."
                )

            # Priprema podataka o novom prostoru
            novi_prostor = {
                "adresa_prostora": adresa,
                "povrsina": povrsina,
                "tip_prostora": tip
            }

            izabrani_prostor = None

        else:
            return render_template(
                "rezervacija.html",
                usluge=usluge,
                prostori=prostori,
                greska="Izaberite prostor za rezervaciju."
            )
        
        # Učitavanje postojećih rezervacija za izabrani prostor i datum
        # Odbijene rezervacije se ne uzimaju u obzir da ne blokiraju termin
        rezervacije = []

        if izabrani_prostor is not None:
            rezervacije = db.session.scalars(
                db.select(Rezervacije).where(
                Rezervacije.sifra_prostora == izabrani_prostor.sifra_prostora,
                Rezervacije.datum_usluge == datum_usluge,
                Rezervacije.status_rezervacije != "Odbijena"
                )
            ).all()

        # Izračunavanje zauzetih vremenskih intervala
        zauzeti_intervali = []

        for rezervacija_postojeca in rezervacije:

            stavke = db.session.scalars(
            db.select(StavkeRezervacije).where(
                StavkeRezervacije.sifra_rezervacije ==
                rezervacija_postojeca.sifra_rezervacije
                )
            ).all()

            trajanje = 0

            for stavka in stavke:
                usluga = db.session.get(Usluge, stavka.sifra_usluge)

                if usluga:
                    trajanje += usluga.trajanje_usluge

            pocetak = datetime.combine(
                datum_usluge,
                rezervacija_postojeca.vreme_usluge
            )

            kraj = pocetak + timedelta(minutes=trajanje)

            zauzeti_intervali.append((pocetak, kraj))

        # Izračunavanje ukupnog trajanja izabranih usluga
        ukupno_trajanje = sum(
            usluga.trajanje_usluge for usluga in izabrane_usluge
        )

        # Pronalaženje slobodnih termina
        slobodni_termini = []

        print("IZABRANE USLUGE:", izabrane_usluge)
        print("UKUPNO TRAJANJE:", ukupno_trajanje)
        print("DATUM:", datum_usluge)

        pocetak_radnog_vremena = datetime.combine(
            datum_usluge, time(8, 0)
        )

        kraj_radnog_vremena = datetime.combine(
            datum_usluge, time(18, 0)
        )

        termin = pocetak_radnog_vremena

        while termin < kraj_radnog_vremena:

            kraj_termina = termin + timedelta(minutes=ukupno_trajanje)

            if kraj_termina <= kraj_radnog_vremena:

                zauzet = False

                for zauzet_pocetak, zauzet_kraj in zauzeti_intervali:

                    if termin < zauzet_kraj and kraj_termina > zauzet_pocetak:
                        zauzet = True
                        break

                if not zauzet:
                    slobodni_termini.append(termin.strftime("%H:%M"))
                    print("SLOBODNI TERMINI:", slobodni_termini)

            termin += timedelta(minutes=30)
            print("SLOBODNI TERMINI:", slobodni_termini)
           

        # Završna potvrda i čuvanje rezervacije
        if request.form.get("korak") == "3":

            # Preuzimanje izabranog vremena
            vreme_unosa = request.form.get("vreme_usluge", "").strip()

            # Ponovna provera dostupnosti termina
            if vreme_unosa not in slobodni_termini:
                return render_template(
                    "rezervacija.html",
                    usluge=usluge,
                    prostori=prostori,
                    izabrane_usluge=izabrane_usluge,
                    izabrani_prostor=izabrani_prostor,
                    novi_prostor=novi_prostor,
                    slobodni_termini=slobodni_termini,
                    korak=2,
                    greska="Izabrani termin više nije dostupan. Izaberite drugi termin."
                )

            # Pretvaranje vremena u Python time objekat
            vreme_usluge = datetime.strptime(
                vreme_unosa, "%H:%M"
            ).time()

            try:
                # Čuvanje novog prostora
                if novi_prostor is not None:

                    prostor = Prostor(
                        adresa_prostora=novi_prostor["adresa_prostora"],
                        povrsina=novi_prostor["povrsina"],
                        tip_prostora=novi_prostor["tip_prostora"]
                    )

                    db.session.add(prostor)
                    db.session.flush()

                    sifra_prostora = prostor.sifra_prostora

                    # Povezivanje prostora sa klijentom
                    veza = KlijentProstor(
                        sifra_klijenta=sifra_klijenta,
                        sifra_prostora=sifra_prostora
                    )

                    db.session.add(veza)

                else:
                    sifra_prostora = izabrani_prostor.sifra_prostora

                # Kreiranje rezervacije
                nova_rezervacija = Rezervacije(
                    sifra_prostora=sifra_prostora,
                    sifra_klijenta=sifra_klijenta,
                    datum_rezervacije=date.today(),
                    datum_usluge=datum_usluge,
                    vreme_usluge=vreme_usluge,
                    status_rezervacije="Na čekanju"
                )

                db.session.add(nova_rezervacija)
                db.session.flush()

                # Čuvanje izabranih usluga
                for usluga in izabrane_usluge:

                    stavka = StavkeRezervacije(
                        sifra_rezervacije=nova_rezervacija.sifra_rezervacije,
                        sifra_usluge=usluga.sifra_usluge
                    )

                    db.session.add(stavka)

                # Čuvanje svih promena u bazi
                db.session.commit()

            except Exception as e:
                print("GREŠKA PRILIKOM ČUVANJA REZERVACIJE:", repr(e))
                print("SQL NAREDBA:", e.statement)
                print("PARAMETRI:", e.params)
                db.session.rollback()
                return render_template(
                    "rezervacija.html",
                    usluge=usluge,
                    prostori=prostori,
                    greska="Došlo je do greške prilikom čuvanja rezervacije."
                    )

            # Povratak na stranicu klijenta nakon uspešnog čuvanja
            return redirect(url_for("stranica_klijenta"))    

        # Provera da li je klijent izabrao slobodan termin
        if request.form.get("korak") == "2":

            vreme_unosa = request.form.get("vreme_usluge", "").strip()

            if vreme_unosa not in slobodni_termini:
                return render_template(
                    "rezervacija.html",
                    usluge=usluge,
                    prostori=prostori,
                    izabrane_usluge=izabrane_usluge,
                    izabrani_prostor=izabrani_prostor,
                    novi_prostor=novi_prostor,
                    slobodni_termini=slobodni_termini,
                    korak=2,
                    greska="Izabrani termin više nije dostupan. Izaberite drugi termin."
                )

            # Pretvaranje izabranog vremena u Python time objekat
            vreme_usluge = datetime.strptime(
                vreme_unosa, "%H:%M"
            ).time()

            # Prikaz podataka za završnu potvrdu
            return render_template(
                "rezervacija.html",
                usluge=usluge,
                prostori=prostori,
                izabrane_usluge=izabrane_usluge,
                izabrani_prostor=izabrani_prostor,
                novi_prostor=novi_prostor,
                datum_usluge=datum_usluge,
                vreme_usluge=vreme_usluge,
                ukupno_trajanje=ukupno_trajanje,
                korak=3
            )

        # Prikaz slobodnih termina
        return render_template(
            "rezervacija.html",
            usluge=usluge,
            prostori=prostori,
            izabrane_usluge=izabrane_usluge,
            izabrani_prostor=izabrani_prostor,
            novi_prostor=novi_prostor,
            datum_usluge=datum_usluge,
            slobodni_termini=slobodni_termini,
            korak=1
        ) 

    # Prikaz forme prilikom prvog otvaranja stranice
    return render_template(
        "rezervacija.html",
        usluge=usluge,
        prostori=prostori,
        korak=2
    )

@app.route("/moje_rezervacije")
def moje_rezervacije():

    # Provera da li je korisnik prijavljeni klijent
    if session.get("uloga") != "klijent":
        return redirect(url_for("login"))

    # Šifra trenutno prijavljenog klijenta
    sifra_klijenta = session.get("sifra_klijenta")

    # Učitavanje rezervacija prijavljenog klijenta
    rezervacije = db.session.scalars(
        db.select(Rezervacije).where(
            Rezervacije.sifra_klijenta == sifra_klijenta
        ) .order_by(
            Rezervacije.datum_usluge.desc()
        )
    ).all()

    # Priprema podataka o prostoru i uslugama za svaku rezervaciju
    podaci_rezervacija = []

    for rezervacija in rezervacije:

        # Učitavanje prostora
        prostor = db.session.get(
            Prostor,
            rezervacija.sifra_prostora
        )

        # Učitavanje usluga iz rezervacije
        usluge = db.session.scalars(
            db.select(Usluge).join(
                StavkeRezervacije,
                Usluge.sifra_usluge == StavkeRezervacije.sifra_usluge
            ).where(
                StavkeRezervacije.sifra_rezervacije ==
                rezervacija.sifra_rezervacije
            )
        ).all()

        # Učitavanje zahteva za izmenu rezervacije
        zahtevi_izmena = db.session.scalars(
            db.select(ZahteviIzmenaRezervacije).where(
                ZahteviIzmenaRezervacije.sifra_rezervacije == rezervacija.sifra_rezervacije
            )
        ).all()

        # Učitavanje posla povezanog sa rezervacijom
        posao = db.session.scalars(
            db.select(IzvrsenjePosla).where(
                IzvrsenjePosla.sifra_rezervacije == rezervacija.sifra_rezervacije
            )
        ).first()

        podaci_rezervacija.append({
            "rezervacija": rezervacija,
            "prostor": prostor,
            "usluge": usluge,
            "zahtevi_izmena": zahtevi_izmena,
            "posao" : posao
        })

    return render_template(
        "moje_rezervacije.html",
        rezervacije=podaci_rezervacija
    )

@app.route("/otkazi_rezervaciju/<int:sifra_rezervacije>", methods=["POST"])
def otkazi_rezervaciju(sifra_rezervacije):

    # Provera da li je korisnik prijavljeni klijent
    if session.get("uloga") != "klijent":
        return redirect(url_for("login"))

    # Šifra trenutno prijavljenog klijenta
    sifra_klijenta = session.get("sifra_klijenta")

    # Učitavanje rezervacije
    rezervacija = db.session.get(
        Rezervacije,
        sifra_rezervacije
    )

    # Provera da li rezervacija postoji i pripada klijentu
    if rezervacija is None or rezervacija.sifra_klijenta != sifra_klijenta:
        return redirect(url_for("moje_rezervacije"))

    # Provera da li je rezervacija već otkazana
    if rezervacija.status_rezervacije == "Otkazana":
        return redirect(url_for("moje_rezervacije"))

    # Promena statusa rezervacije
    rezervacija.status_rezervacije = "Otkazana"

    rezervacija.razlog_otkazivanja = "klijent"

    # Čuvanje promena u bazi
    db.session.commit()

    return redirect(url_for("moje_rezervacije"))


@app.route("/izmeni_rezervaciju/<int:sifra_rezervacije>", methods=["GET", "POST"])
def izmeni_rezervaciju(sifra_rezervacije):

    # Provera da li je korisnik prijavljeni klijent
    if session.get("uloga") != "klijent":
        return redirect(url_for("login"))

    sifra_klijenta = session.get("sifra_klijenta")

    # Učitavanje rezervacije
    rezervacija = db.session.get(Rezervacije, sifra_rezervacije)

    # Provera da li rezervacija postoji i pripada klijentu
    if rezervacija is None or rezervacija.sifra_klijenta != sifra_klijenta:
        return redirect(url_for("moje_rezervacije"))

    # Otkazane rezervacije ne mogu da se menjaju
    if rezervacija.status_rezervacije == "Otkazana":
        return redirect(url_for("moje_rezervacije"))

    # Učitavanje aktivnih usluga
    usluge = db.session.scalars(
        db.select(Usluge).where(Usluge.aktivna == True)
    ).all()

    # Učitavanje trenutno izabranih usluga
    postojece_stavke = db.session.scalars(
        db.select(StavkeRezervacije).where(
            StavkeRezervacije.sifra_rezervacije == sifra_rezervacije
        )
    ).all()

    postojece_sifre = [
        stavka.sifra_usluge for stavka in postojece_stavke
    ]

    if request.method == "POST":

        # Preuzimanje izabranih usluga
        izabrane_sifre = request.form.getlist("usluge")

        if not izabrane_sifre:
            if len(izabrane_sifre) != len(set(izabrane_sifre)):
                return render_template(
                    "izmena_rezervacije.html",
                    rezervacija=rezervacija,
                    usluge=usluge,
                    postojece_sifre=postojece_sifre,
                    greska="Morate izabrati bar jednu uslugu."
            )

        try:
            izabrane_sifre = [int(sifra) for sifra in izabrane_sifre]
        except ValueError:
            return render_template(
                "izmena_rezervacije.html",
                rezervacija=rezervacija,
                usluge=usluge,
                postojece_sifre=postojece_sifre,
                greska="Izabrane usluge nisu ispravne."
            )

        # Provera dostupnosti izabranih usluga
        izabrane_usluge = db.session.scalars(
            db.select(Usluge).where(
                Usluge.sifra_usluge.in_(izabrane_sifre),
                Usluge.aktivna == True
            )
        ).all()

        if len(izabrane_usluge) != len(set(izabrane_sifre)):
            return render_template(
                "izmena_rezervacije.html",
                rezervacija=rezervacija,
                usluge=usluge,
                postojece_sifre=postojece_sifre,
                greska="Neka od izabranih usluga nije dostupna."
            )

        # Preuzimanje novog datuma
        datum_unosa = request.form.get("datum_usluge", "").strip()

        try:
            novi_datum = datetime.strptime(
                datum_unosa, "%Y-%m-%d"
            ).date()
        except ValueError:
            return render_template(
                "izmena_rezervacije.html",
                rezervacija=rezervacija,
                usluge=usluge,
                postojece_sifre=postojece_sifre,
                greska="Unesite ispravan datum."
            )

        # Preuzimanje novog vremena
        vreme_unosa = request.form.get("vreme_usluge", "").strip()

        try:
            novo_vreme = datetime.strptime(
                vreme_unosa, "%H:%M"
            ).time()
        except ValueError:
            return render_template(
                "izmena_rezervacije.html",
                rezervacija=rezervacija,
                usluge=usluge,
                postojece_sifre=postojece_sifre,
                greska="Izaberite ispravno vreme."
            )

        # Ukupno trajanje novih usluga
        ukupno_trajanje = sum(
            usluga.trajanje_usluge for usluga in izabrane_usluge
        )

        # Učitavanje drugih rezervacija za isti prostor i datum
        druge_rezervacije = db.session.scalars(
            db.select(Rezervacije).where(
                Rezervacije.sifra_prostora == rezervacija.sifra_prostora,
                Rezervacije.datum_usluge == novi_datum,
                Rezervacije.sifra_rezervacije != sifra_rezervacije,
                Rezervacije.status_rezervacije != "Odbijena",
                Rezervacije.status_rezervacije != "Otkazana"
            )
        ).all()

        zauzeti_intervali = []

        for druga_rezervacija in druge_rezervacije:

            stavke = db.session.scalars(
                db.select(StavkeRezervacije).where(
                    StavkeRezervacije.sifra_rezervacije ==
                    druga_rezervacija.sifra_rezervacije
                )
            ).all()

            trajanje = 0

            for stavka in stavke:
                usluga = db.session.get(Usluge, stavka.sifra_usluge)

                if usluga:
                    trajanje += usluga.trajanje_usluge

            pocetak = datetime.combine(
                novi_datum,
                druga_rezervacija.vreme_usluge
            )

            kraj = pocetak + timedelta(minutes=trajanje)

            zauzeti_intervali.append((pocetak, kraj))

        # Provera radnog vremena i zauzetosti termina
        pocetak_termina = datetime.combine(novi_datum, novo_vreme)
        kraj_termina = pocetak_termina + timedelta(
            minutes=ukupno_trajanje
        )

        pocetak_radnog_vremena = datetime.combine(
            novi_datum, time(8, 0)
        )

        kraj_radnog_vremena = datetime.combine(
            novi_datum, time(18, 0)
        )

        if (
            pocetak_termina < pocetak_radnog_vremena
            or kraj_termina > kraj_radnog_vremena
        ):
            return render_template(
                "izmena_rezervacije.html",
                rezervacija=rezervacija,
                usluge=usluge,
                postojece_sifre=postojece_sifre,
                greska="Termin mora biti u okviru radnog vremena od 08:00 do 18:00."
            )

        for zauzet_pocetak, zauzet_kraj in zauzeti_intervali:
            if pocetak_termina < zauzet_kraj and kraj_termina > zauzet_pocetak:
                return render_template(
                    "izmena_rezervacije.html",
                    rezervacija=rezervacija,
                    usluge=usluge,
                    postojece_sifre=postojece_sifre,
                    greska="Izabrani termin nije slobodan."
                )
            
# Kreiranje zahteva za izmenu rezervacije
        try:
            zahtev = ZahteviIzmenaRezervacije(
                sifra_rezervacije=sifra_rezervacije,
                datum_usluge=novi_datum,
                vreme_usluge=novo_vreme,
                status_zahteva="Na čekanju"
            )

            db.session.add(zahtev)
            db.session.flush()

            # Čuvanje usluga iz zahteva
            for usluga in izabrane_usluge:
                nova_stavka = StavkeZahtevaIzmene(
                    sifra_zahteva=zahtev.sifra_zahteva,
                    sifra_usluge=usluga.sifra_usluge
                )

                db.session.add(nova_stavka)

            db.session.commit()

        except Exception as e:
            print(
                "GREŠKA PRILIKOM SLANJA ZAHTEVA ZA IZMENU:",
                repr(e)
            )

            db.session.rollback()

            return render_template(
                "izmena_rezervacije.html",
                rezervacija=rezervacija,
                usluge=usluge,
                postojece_sifre=postojece_sifre,
                greska="Došlo je do greške prilikom slanja zahteva za izmenu."
            )

        # Ako je zahtev uspešno sačuvan, vraćamo klijenta na rezervacije
        return redirect(url_for("moje_rezervacije"))

    # Prikaz stranice prilikom GET zahteva
    return render_template(
        "izmena_rezervacije.html",
        rezervacija=rezervacija,
        usluge=usluge,
        postojece_sifre=postojece_sifre
    )



# PREGLED PROSTORA KLIJENTA

@app.route("/moji_prostori")
def moji_prostori():

    # Provera da li je korisnik prijavljeni klijent
    if session.get("uloga") != "klijent":
        return redirect(url_for("login"))

    # Šifra trenutno prijavljenog klijenta
    sifra_klijenta = session.get("sifra_klijenta")

    # Učitavanje samo prostora povezanih sa prijavljenim klijentom
    prostori = db.session.scalars(
        db.select(Prostor).join(
            KlijentProstor,
            Prostor.sifra_prostora == KlijentProstor.sifra_prostora
        ).where(
            KlijentProstor.sifra_klijenta == sifra_klijenta
        )
    ).all()

    return render_template(
        "moji_prostori.html",
        prostori=prostori
    )


# BRISANJE PROSTORA IZ LISTE KLIJENTA

@app.route("/obrisi_prostor/<int:sifra_prostora>", methods=["POST"])
def obrisi_prostor(sifra_prostora):

    # Provera da li je korisnik prijavljeni klijent
    if session.get("uloga") != "klijent":
        return redirect(url_for("login"))

    sifra_klijenta = session.get("sifra_klijenta")

    # Provera da li prostor pripada listi prijavljenog klijenta
    veza = db.session.get(
        KlijentProstor,
        (sifra_klijenta, sifra_prostora)
    )

    if veza is None:
        return redirect(url_for("moji_prostori"))

    # Uklanjanje veze između klijenta i prostora
    db.session.delete(veza)

    # Provera da li je prostor povezan sa nekim drugim klijentom
    druga_veza = db.session.scalars(
        db.select(KlijentProstor).where(
            KlijentProstor.sifra_prostora == sifra_prostora
        )
    ).first()

    # Provera da li prostor ima rezervacije
    postoje_rezervacije = db.session.scalars(
        db.select(Rezervacije).where(
            Rezervacije.sifra_prostora == sifra_prostora
        )
    ).first()

    # Ako nema drugih klijenata ni rezervacija, briše se i prostor
    if druga_veza is None and postoje_rezervacije is None:
        prostor = db.session.get(Prostor, sifra_prostora)

        if prostor is not None:
            db.session.delete(prostor)

    db.session.commit()

    return redirect(url_for("moji_prostori"))


if __name__ == "__main__":
    app.run(debug=True)
