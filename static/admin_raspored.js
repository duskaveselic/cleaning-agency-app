// PODACI KOJE JE POSLAO FLASK
const podaciElement = document.getElementById("podaci-termina");
const termini = JSON.parse(podaciElement.textContent);


// ELEMENTI KALENDARA
const nazivMeseca = document.getElementById("naziv-meseca");
const godinaElement = document.getElementById("godina");
const daniKalendara = document.getElementById("dani-kalendara");

const prethodniMesecDugme = document.getElementById("prethodni-mesec");
const sledeciMesecDugme = document.getElementById("sledeci-mesec");
const danasDugme = document.getElementById("danas-dugme");


// ELEMENTI DNEVNOG PREGLEDA
const izabraniDatumElement = document.getElementById("izabrani-datum");
const brojTerminaElement = document.getElementById("broj-termina");
const listaTermina = document.getElementById("lista-termina");


// TRENUTNI DATUM
const danas = new Date();

let prikazaniMesec = danas.getMonth();
let prikazanaGodina = danas.getFullYear();

let izabraniDatum = null;


// NAZIVI MESECI
const meseci = [
    "januar", "februar", "mart", "april",
    "maj", "jun", "jul", "avgust",
    "septembar", "oktobar", "novembar", "decembar"
];


// FORMAT DATUMA
function formatirajDatum(datum) {
    const godina = datum.getFullYear();
    const mesec = String(datum.getMonth() + 1).padStart(2, "0");
    const dan = String(datum.getDate()).padStart(2, "0");

    return `${godina}-${mesec}-${dan}`;
}


// ODREĐIVANJE STATUSA
function odrediStatus(termin) {

    const statusRezervacije =
        (termin.statusRezervacije || "").toLowerCase();

    const statusPosla =
        (termin.statusPosla || "").toLowerCase();

    if (statusRezervacije.includes("otkaz")) {
        return "otkazano";
    }

    if (statusPosla.includes("nije dodeljen")) {
        return "nedodeljen";
    }

    if (statusPosla.includes("zavr")) {
        return "zavrseno";
    }

    if (statusPosla.includes("toku")) {
        return "u-toku";
    }

    return "predstoji";
}


// NAZIV STATUSA
function nazivStatusa(status) {

    if (status === "u-toku") return "U toku";
    if (status === "zavrseno") return "Završeno";
    if (status === "otkazano") return "Otkazano";
    if (status === "nedodeljen") return "Nije dodeljen";

    return "Predstoji";
}


// CRTANJE KALENDARA
function prikaziKalendar() {

    daniKalendara.innerHTML = "";

    nazivMeseca.textContent = meseci[prikazaniMesec];
    godinaElement.textContent = prikazanaGodina;


    const prviDan = new Date(
        prikazanaGodina,
        prikazaniMesec,
        1
    );

    const poslednjiDan = new Date(
        prikazanaGodina,
        prikazaniMesec + 1,
        0
    );


    // POMERANJE DA NEDELJA POČINJE PONEDELJKOM
    let pomeraj = prviDan.getDay();

    if (pomeraj === 0) {
        pomeraj = 6;
    } else {
        pomeraj--;
    }


    const pocetniDatum = new Date(
        prikazanaGodina,
        prikazaniMesec,
        1 - pomeraj
    );


    const brojPolja =
        Math.ceil((pomeraj + poslednjiDan.getDate()) / 7) * 7;


    // PRIKAZ SVIH DATUMA
    for (let i = 0; i < brojPolja; i++) {

        const datum = new Date(pocetniDatum);

        datum.setDate(pocetniDatum.getDate() + i);

        const datumTekst = formatirajDatum(datum);

        const dan = document.createElement("div");

        dan.classList.add("kalendar-dan");


        if (datum.getMonth() !== prikazaniMesec) {
            dan.classList.add("drugi-mesec");
        }

        if (datumTekst === formatirajDatum(danas)) {
            dan.classList.add("danas");
        }

        if (datumTekst === izabraniDatum) {
            dan.classList.add("izabran");
        }


        // BROJ DANA
        const brojDana = document.createElement("span");

        brojDana.classList.add("broj-dana");
        brojDana.textContent = datum.getDate();

        dan.appendChild(brojDana);


        // REZERVACIJE ZA TAJ DAN
        const terminiZaDan = termini.filter(termin =>
            termin.datum === datumTekst && 
            !(termin.statusRezervacije || "").toLowerCase().includes("otkaz")
        );


        // OBOJENE OZNAKE
        terminiZaDan.slice(0, 3).forEach(termin => {

            const oznaka = document.createElement("span");

            const status = odrediStatus(termin);

            oznaka.classList.add("kalendar-dogadjaj", status);

            oznaka.textContent = termin.vreme;

            dan.appendChild(oznaka);
        });


        // BROJ DODATNIH REZERVACIJA
        if (terminiZaDan.length > 3) {

            const josTermina = document.createElement("span");

            josTermina.classList.add("kalendar-dogadjaj");

            josTermina.textContent =
                `+${terminiZaDan.length - 3} još`;

            dan.appendChild(josTermina);
        }


        // KLIK NA DATUM
        dan.addEventListener("click", function() {

            izabraniDatum = datumTekst;

            prikaziKalendar();

            prikaziTermineZaDan(datumTekst);
        });


        daniKalendara.appendChild(dan);
    }
}


// PRIKAZ REZERVACIJA ZA IZABRANI DAN
function prikaziTermineZaDan(datumTekst) {

    const dnevniTermini = termini.filter(termin =>
        termin.datum === datumTekst && 
        !(termin.statusRezervacije || "").toLowerCase().includes("otkaz")
    );


    // LEP PRIKAZ DATUMA
    const datum = new Date(datumTekst + "T12:00:00");

    const lepDatum = datum.toLocaleDateString("sr-Latn-RS", {
        weekday: "long",
        day: "numeric",
        month: "long",
        year: "numeric"
    });

    izabraniDatumElement.textContent =
        lepDatum.charAt(0).toUpperCase() + lepDatum.slice(1);


    // BROJ REZERVACIJA
    brojTerminaElement.textContent =
        dnevniTermini.length === 1
            ? "1 rezervacija za ovaj dan"
            : `${dnevniTermini.length} rezervacija za ovaj dan`;


    listaTermina.innerHTML = "";


    // AKO NEMA REZERVACIJA
    if (dnevniTermini.length === 0) {

        listaTermina.innerHTML = `
            <div class="prazan-pregled">
                <span>📅</span>
                <p>Za ovaj dan nema rezervacija.</p>
            </div>
        `;

        return;
    }


    // PRIKAZ SVAKE REZERVACIJE
    dnevniTermini.forEach(termin => {

        const status = odrediStatus(termin);

        const kartica = document.createElement("div");

        kartica.classList.add("termin-kartica", status);


        // USLUGE
        const naslovUsluga =
            termin.usluge && termin.usluge.length
                ? termin.usluge.join(", ")
                : "Usluga nije navedena";


        // ZAPOSLENI
        const zaposleniTekst =
            termin.zaposleni && termin.zaposleni.length
                ? termin.zaposleni.join(", ")
                : "Još nije dodeljen zaposleni";


        // DETALJI REZERVACIJE
        const detalji = document.createElement("div");

        const vreme = document.createElement("div");
        vreme.classList.add("termin-vreme");
        vreme.textContent = termin.vreme;

        const oznakaStatusa = document.createElement("span");
        oznakaStatusa.classList.add("termin-status", status);
        oznakaStatusa.textContent = nazivStatusa(status);

        const vrh = document.createElement("div");
        vrh.classList.add("termin-vrh");
        vrh.append(vreme, oznakaStatusa);


        const naslov = document.createElement("h3");
        naslov.textContent = naslovUsluga;


        const adresa = document.createElement("p");
        adresa.classList.add("termin-detalj");
        adresa.textContent =
            `📍 ${termin.adresa || "Adresa nije dostupna"}`;


        const prostor = document.createElement("p");
        prostor.classList.add("termin-detalj");
        prostor.textContent =
            `🏢 ${termin.tipProstora || "Tip prostora nije naveden"}` +
            (termin.povrsina ? ` · ${termin.povrsina} m²` : "");


        const zaposleni = document.createElement("p");
        zaposleni.classList.add("termin-detalj");
        zaposleni.textContent = `👤 ${zaposleniTekst}`;


        detalji.append(
            vrh,
            naslov,
            adresa,
            prostor,
            zaposleni
        );

        kartica.appendChild(detalji);

        listaTermina.appendChild(kartica);
    });
}


// PRETHODNI MESEC
prethodniMesecDugme.addEventListener("click", function() {

    prikazaniMesec--;

    if (prikazaniMesec < 0) {
        prikazaniMesec = 11;
        prikazanaGodina--;
    }

    prikaziKalendar();
});


// SLEDEĆI MESEC
sledeciMesecDugme.addEventListener("click", function() {

    prikazaniMesec++;

    if (prikazaniMesec > 11) {
        prikazaniMesec = 0;
        prikazanaGodina++;
    }

    prikaziKalendar();
});


// DUGME DANAS
danasDugme.addEventListener("click", function() {

    prikazaniMesec = danas.getMonth();
    prikazanaGodina = danas.getFullYear();

    izabraniDatum = formatirajDatum(danas);

    prikaziKalendar();

    prikaziTermineZaDan(izabraniDatum);
});


// POČETNI PRIKAZ
prikaziKalendar();
