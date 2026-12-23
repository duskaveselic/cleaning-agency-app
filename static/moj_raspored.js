// PODACI O TERMINIMA KOJE JE POSLAO FLASK
const podaciElement = document.getElementById("podaci-termina");
const termini = JSON.parse(podaciElement.textContent);


// ELEMENTI KALENDARA
const nazivMeseca = document.getElementById("naziv-meseca");
const godinaElement = document.getElementById("godina");
const daniKalendara = document.getElementById("dani-kalendara");

const prethodniMesecDugme = document.getElementById("prethodni-mesec");
const sledeciMesecDugme = document.getElementById("sledeci-mesec");
const danasDugme = document.getElementById("danas-dugme");


// TRENUTNI DATUM I IZABRANI MESEC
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


// PRETVARANJE DATUMA U FORMAT YYYY-MM-DD
function formatirajDatum(datum) {
    const godina = datum.getFullYear();
    const mesec = String(datum.getMonth() + 1).padStart(2, "0");
    const dan = String(datum.getDate()).padStart(2, "0");

    return `${godina}-${mesec}-${dan}`;
}


// ODREĐIVANJE CSS KLASE NA OSNOVU STATUSA
function odrediStatus(termin) {
    const statusRezervacije = termin.statusRezervacije.toLowerCase();
    const statusPosla = termin.statusPosla.toLowerCase();

    if (statusRezervacije.includes("otkaz")) {
        return "otkazano";
    }

    if (statusPosla.includes("zavr")) {
        return "zavrseno";
    }

    if (statusPosla.includes("toku")) {
        return "u-toku";
    }

    return "predstoji";
}


// CRTANJE KALENDARA
function prikaziKalendar() {

    daniKalendara.innerHTML = "";

    nazivMeseca.textContent = meseci[prikazaniMesec];
    godinaElement.textContent = prikazanaGodina;


    // PRVI DAN U MESECU
    const prviDan = new Date(prikazanaGodina, prikazaniMesec, 1);

    // POSLEDNJI DAN U MESECU
    const poslednjiDan = new Date(prikazanaGodina, prikazaniMesec + 1, 0);

    // PONEDELJAK JE PRVI DAN NEDELJE
    let pomeraj = prviDan.getDay();

    if (pomeraj === 0) {
        pomeraj = 6;
    } else {
        pomeraj--;
    }


    // DATUM OD KOGA POČINJE PRIKAZ KALENDARA
    const pocetniDatum = new Date(
        prikazanaGodina,
        prikazaniMesec,
        1 - pomeraj
    );


    // BROJ POLJA U KALENDARU
    const brojPolja = Math.ceil((pomeraj + poslednjiDan.getDate()) / 7) * 7;


    // PRAVLJENJE SVIH DANA
    for (let i = 0; i < brojPolja; i++) {

        const datum = new Date(pocetniDatum);
        datum.setDate(pocetniDatum.getDate() + i);

        const datumTekst = formatirajDatum(datum);

        const dan = document.createElement("div");
        dan.classList.add("kalendar-dan");


        // DANI KOJI NE PRIPADAJU IZABRANOM MESECU
        if (datum.getMonth() !== prikazaniMesec) {
            dan.classList.add("drugi-mesec");
        }


        // DANAŠNJI DAN
        if (datumTekst === formatirajDatum(danas)) {
            dan.classList.add("danas");
        }


        // IZABRANI DAN
        if (datumTekst === izabraniDatum) {
            dan.classList.add("izabran");
        }


        // BROJ DANA
        const brojDana = document.createElement("span");
        brojDana.classList.add("broj-dana");
        brojDana.textContent = datum.getDate();

        dan.appendChild(brojDana);


        // TERMINI ZA OVAJ DAN
        const terminiZaDan = termini.filter(termin =>
            termin.datum === datumTekst &&
            !termin.statusRezervacije.toLowerCase().includes("otkaz")
        );


        // PRIKAZ OBOJENIH OZNAKA
        terminiZaDan.slice(0, 3).forEach(termin => {

            const oznaka = document.createElement("span");

            const status = odrediStatus(termin);

            oznaka.classList.add("kalendar-dogadjaj", status);
            oznaka.textContent = termin.vreme;

            dan.appendChild(oznaka);
        });


        // AKO IMA VIŠE OD TRI TERMINA
        if (terminiZaDan.length > 3) {
            const josTermina = document.createElement("span");

            josTermina.classList.add("kalendar-dogadjaj");
            josTermina.textContent = `+${terminiZaDan.length - 3} još`;

            dan.appendChild(josTermina);
        }


        // KLIK NA DAN
        dan.addEventListener("click", function() {

            izabraniDatum = datumTekst;

            prikaziKalendar();
            prikaziTermineZaDan(datumTekst);

        });


        daniKalendara.appendChild(dan);
    }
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


// POVRATAK NA DANAS
danasDugme.addEventListener("click", function() {

    prikazaniMesec = danas.getMonth();
    prikazanaGodina = danas.getFullYear();

    izabraniDatum = formatirajDatum(danas);

    prikaziKalendar();
    prikaziTermineZaDan(izabraniDatum);

});


// POČETNI PRIKAZ
prikaziKalendar();


// PRIKAZ TERMINA ZA IZABRANI DAN
function prikaziTermineZaDan(datumTekst) {

    const izabraniDatumElement = document.getElementById("izabrani-datum");
    const brojTerminaElement = document.getElementById("broj-termina");
    const listaTermina = document.getElementById("lista-termina");

    // PRONALAŽENJE TERMINA ZA IZABRANI DATUM
    const dnevniTermini = termini.filter(termin =>
        termin.datum === datumTekst &&
        !termin.statusRezervacije.toLowerCase().includes("otkaz")
    );

    // FORMATIRANJE DATUMA ZA NASLOV
    const datum = new Date(datumTekst + "T12:00:00");

    const lepDatum = datum.toLocaleDateString("sr-Latn-RS", {
        weekday: "long",
        day: "numeric",
        month: "long",
        year: "numeric"
    });

    izabraniDatumElement.textContent =
        lepDatum.charAt(0).toUpperCase() + lepDatum.slice(1);

    // BROJ TERMINA
    brojTerminaElement.textContent =
        dnevniTermini.length === 1
            ? "1 termin za ovaj dan"
            : `${dnevniTermini.length} termina za ovaj dan`;

    // PRAŽNJENJE PRETHODNOG PRIKAZA
    listaTermina.innerHTML = "";

    // AKO NEMA TERMINA
    if (dnevniTermini.length === 0) {

        listaTermina.innerHTML = `
            <div class="prazan-pregled">
                <span>📅</span>
                <p>Za ovaj dan nemate dodeljenih termina.</p>
            </div>
        `;

        return;
    }

    // PRIKAZ SVAKOG TERMINA
    dnevniTermini.forEach(termin => {

        const status = odrediStatus(termin);

        let nazivStatusa = "Predstoji";

        if (status === "u-toku") {
            nazivStatusa = "U toku";
        } else if (status === "zavrseno") {
            nazivStatusa = "Završeno";
        } else if (status === "otkazano") {
            nazivStatusa = "Otkazano";
        }

        const kartica = document.createElement("div");
        kartica.classList.add("termin-kartica", status);

        const naslovUsluga = termin.usluge && termin.usluge.length
            ? termin.usluge.join(", ")
            : "Usluga nije navedena";

        let porukaOtkazivanja = "";

        if (termin.statusRezervacije === "Otkazana") {

            if (termin.razlogOtkazivanja === "usluga_nedostupna") {

                porukaOtkazivanja =
                    "Rezervacija je otkazana – ova usluga više nije dostupna.";

            } else {

                porukaOtkazivanja = "Rezervacija je otkazana.";

            }
        }    

        kartica.innerHTML = `
            <div class="termin-vrh">
                <span class="termin-vreme">${termin.vreme}</span>
                <span class="termin-status ${status}">${nazivStatusa}</span>
            </div>

            <h3>${naslovUsluga}</h3>

            <p class="termin-detalj">
                📍 ${termin.adresa || "Adresa nije dostupna"}
            </p>

            <p class="termin-detalj">
                🏢 ${termin.tipProstora || "Tip prostora nije naveden"}
                ${termin.povrsina ? " · " + termin.povrsina + " m²" : ""}
            </p>
        `;

        listaTermina.appendChild(kartica);
    });
}
