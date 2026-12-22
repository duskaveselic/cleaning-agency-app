from flask_sqlalchemy import SQLAlchemy
db = SQLAlchemy()

class Klijenti(db.Model):
    __tablename__ = "Klijenti"

    sifra_klijenta = db.Column(db.Integer, primary_key=True)
    ime = db.Column(db.String(225))
    prezime = db.Column(db.String(225))
    telefon = db.Column(db.String(225))
    email = db.Column(db.String(225))

class Prostor(db.Model):
    __tablename__ = "Prostor"

    sifra_prostora = db.Column(db.Integer, primary_key=True)
    adresa_prostora = db.Column(db.String(225))
    povrsina = db.Column(db.Float)
    tip_prostora = db.Column(db.String(225))


class KlijentProstor(db.Model):
    __tablename__ = "Klijent_prostor"

    sifra_klijenta = db.Column(
        db.Integer,
        db.ForeignKey("Klijenti.sifra_klijenta"),
        primary_key=True
    )
    sifra_prostora = db.Column(
        db.Integer,
        db.ForeignKey("Prostor.sifra_prostora"),
        primary_key=True
    )


class Usluge(db.Model):
    __tablename__ = "Usluge"

    sifra_usluge = db.Column(db.Integer, primary_key=True)
    naziv_usluge = db.Column(db.String(225))
    opis_usluge = db.Column(db.String(225))
    cena_usluge = db.Column(db.Numeric(10, 2))
    trajanje_usluge = db.Column(db.Integer)
    slika_usluge = db.Column(db.String(255), nullable=True)
    aktivna = db.Column(db.Boolean, default=True, nullable=False)

class Rezervacije(db.Model):
    __tablename__ = "Rezervacije"

    sifra_rezervacije = db.Column(db.Integer, primary_key=True)
    razlog_otkazivanja = db.Column(db.String(50), nullable=True)
    sifra_prostora = db.Column(
        db.Integer,
        db.ForeignKey("Prostor.sifra_prostora")
    )
    sifra_klijenta = db.Column(
        db.Integer,
        db.ForeignKey("Klijenti.sifra_klijenta"),
        nullable=True
    )
    datum_rezervacije = db.Column(db.Date)
    datum_usluge = db.Column(db.Date)
    vreme_usluge = db.Column(db.Time)
    status_rezervacije = db.Column(db.String(225))
    izmenjena = db.Column(db.Boolean, default=False, nullable=False)


class StavkeRezervacije(db.Model):
    __tablename__ = "Stavke_rezervacije"

    sifra_rezervacije = db.Column(
        db.Integer,
        db.ForeignKey("Rezervacije.sifra_rezervacije"),
        primary_key=True
    )
    sifra_usluge = db.Column(
        db.Integer,
        db.ForeignKey("Usluge.sifra_usluge"),
        primary_key=True
    )


class ZahteviIzmenaRezervacije(db.Model):
    __tablename__ = "Zahtevi_izmena_rezervacije"

    sifra_zahteva = db.Column(db.Integer, primary_key=True)

    sifra_rezervacije = db.Column(
        db.Integer,
        db.ForeignKey("Rezervacije.sifra_rezervacije"),
        nullable=False
    )

    datum_usluge = db.Column(db.Date, nullable=False)
    vreme_usluge = db.Column(db.Time, nullable=False)

    status_zahteva = db.Column(
        db.String(225),
        default="Na čekanju",
        nullable=False
    )


class StavkeZahtevaIzmene(db.Model):
    __tablename__ = "Stavke_zahteva_izmene"

    sifra_zahteva = db.Column(
        db.Integer,
        db.ForeignKey("Zahtevi_izmena_rezervacije.sifra_zahteva"),
        primary_key=True
    )

    sifra_usluge = db.Column(
        db.Integer,
        db.ForeignKey("Usluge.sifra_usluge"),
        primary_key=True
    )



class Zaposleni(db.Model):
    __tablename__ = "Zaposleni"

    sifra_zaposlenog = db.Column(db.Integer, primary_key=True)
    ime = db.Column(db.String(225))
    prezime = db.Column(db.String(225))
    telefon = db.Column(db.String(225))
    email = db.Column(db.String(225))
    status_zaposlenog = db.Column(db.String(225))


class IzvrsenjePosla(db.Model):
    __tablename__ = "Izvrsenje_posla"

    sifra_posla = db.Column(db.Integer, primary_key=True)
    sifra_rezervacije = db.Column(
        db.Integer,
        db.ForeignKey("Rezervacije.sifra_rezervacije")
    )
    datum_dodele = db.Column(db.Date)
    datum_pocetka = db.Column(db.Date)
    datum_zavrsetka = db.Column(db.Date)
    status_izvrsenja = db.Column(db.String(225))
    izvestaj_o_poslu = db.Column(db.String(225))


class RasporedZaposlenih(db.Model):
    __tablename__ = "Raspored_zaposlenih"

    sifra_posla = db.Column(
        db.Integer,
        db.ForeignKey("Izvrsenje_posla.sifra_posla"),
        primary_key=True
    )
    sifra_zaposlenog = db.Column(
        db.Integer,
        db.ForeignKey("Zaposleni.sifra_zaposlenog"),
        primary_key=True
    )

class KorisnickiNalog(db.Model):
    __tablename__ = "Korisnicki_nalog"

    korisnicko_ime = db.Column(db.String(225), primary_key=True)
    lozinka_naloga = db.Column(db.String(255), nullable=False)
    uloga = db.Column(db.String(50), nullable=False)

    sifra_klijenta = db.Column(
        db.Integer,
        db.ForeignKey("Klijenti.sifra_klijenta"),
        unique=True,
        nullable=True
    )

    sifra_zaposlenog = db.Column(
        db.Integer,
        db.ForeignKey("Zaposleni.sifra_zaposlenog"),
        unique=True,
        nullable=True
    )
