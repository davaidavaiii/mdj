// Lancer avec :  node --test defi365/tests/test_defi365.js
const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const { Appareil } = require("./faux_scriptable.js");

const FONCTIONS = "numeroDuJour, cleDuJour, numeroDeCle, dateEnFrancais, phaseDuDefi, "
  + "prochainRafraichissement, calculerStats, prochainPalier, donneesVides, formaterNombre, "
  + "formaterTaille, nomDeBase, cheminDepuisUrl, OBJECTIF_ANNUEL, pluriel";
const outils = () => new Appareil().lancer("2027-01-01T10:00", [], { exporter: FONCTIONS });

/** Lance, et vérifie que le scénario s'est déroulé exactement comme prévu. */
async function jouer(app, quand, reponses, options) {
  const j = await app.lancer(quand, reponses, options);
  assert.deepEqual(j.imprevus, []);
  assert.deepEqual(j.reste, []);
  assert.ok(j.fini);
  return j;
}
/** Appareil déjà installé en stockage local. */
async function installe(jour = "2027-01-01T10:00") {
  const app = new Appareil();
  await jouer(app, jour, ["Sur cet iPhone", null]);
  return app;
}
const fichier = (app, nom = "defi365.json") => app.chemin("local", "Defi365", nom);
const sansErreur = (j) => assert.ok(!j.alertes.some((a) => a.startsWith("Un problème")), j.alertes.join("\n"));

// ---------------- Dates ----------------

test("dates : chaque heure de 2027, dans des fuseaux avec et sans heure d'été", async () => {
  const fuseauInitial = process.env.TZ;
  try {
    for (const fuseau of ["Europe/Paris", "America/New_York", "America/Santiago",
      "Australia/Lord_Howe", "Pacific/Auckland", "Pacific/Kiritimati", "UTC"]) {
      process.env.TZ = fuseau;
      const o = await outils();
      const vus = new Set();
      let precedent = 0;
      const fin = new Date(2028, 0, 1).getTime();
      for (let t = new Date(2027, 0, 1).getTime(); t < fin; t += 1800000) {
        const d = new Date(t);
        const n = o.numeroDuJour(d);
        assert.ok(n === precedent || n === precedent + 1, `${fuseau} ${d}`);
        const attendu = [d.getFullYear(), d.getMonth() + 1, d.getDate()]
          .map((x) => String(x).padStart(2, "0")).join("-");
        assert.equal(o.cleDuJour(n), attendu);
        assert.equal(o.numeroDeCle(attendu), n);
        vus.add(n);
        precedent = n;
      }
      assert.equal(vus.size, 365, fuseau);
      assert.equal(precedent, 365);
    }
  } finally {
    if (fuseauInitial === undefined) delete process.env.TZ; else process.env.TZ = fuseauInitial;
  }
});

test("dates : hors 2027 et rafraîchissement après minuit", async () => {
  const o = await outils();
  assert.equal(o.numeroDuJour(new Date(2026, 11, 31, 23, 59)), 0);
  assert.equal(o.phaseDuDefi(0), "avant");
  assert.equal(o.numeroDuJour(new Date(2028, 0, 1)), 366);
  assert.equal(o.phaseDuDefi(366), "apres");
  const tard = o.prochainRafraichissement(new Date(2027, 2, 27, 23, 50));
  assert.deepEqual([tard.getDate(), tard.getHours(), tard.getMinutes()], [28, 0, 0]);
  const midi = o.prochainRafraichissement(new Date(2027, 2, 27, 12, 0));
  assert.deepEqual([midi.getHours(), midi.getMinutes()], [12, 30]);
  assert.equal(o.dateEnFrancais(1), "1er janvier");
  assert.equal(o.dateEnFrancais(365), "31 décembre");
});

// ---------------- Totaux et séries ----------------

test("totaux : année parfaite = 66 795", async () => {
  const o = await outils();
  const d = o.donneesVides();
  for (let n = 1; n <= 365; n++) d.jours[o.cleDuJour(n)] = { pompes: n };
  assert.deepEqual(o.calculerStats(d, 365), { total: 66795, reussis: 365, serie: 365 });
  assert.deepEqual(o.calculerStats(d, 400), { total: 66795, reussis: 365, serie: 365 });
  assert.equal(o.OBJECTIF_ANNUEL, 365 * 366 / 2);
  assert.equal(o.formaterNombre(66795), "66\u202f795");
});

test("séries : journée en cours, trou, après le défi", async () => {
  const o = await outils();
  const d = o.donneesVides();
  const noter = (n, p) => { d.jours[o.cleDuJour(n)] = { pompes: p }; };
  assert.equal(o.calculerStats(d, 1).serie, 0);
  [1, 2, 3, 5, 6].forEach((n) => noter(n, n));
  noter(4, 3); // raté d'une pompe
  assert.equal(o.calculerStats(d, 7).serie, 2, "aujourd'hui pas fini : la série d'hier tient");
  assert.equal(o.calculerStats(d, 6).serie, 2);
  assert.equal(o.calculerStats(d, 8).serie, 0, "hier raté : série perdue");
  noter(4, 10);
  assert.deepEqual(o.calculerStats(d, 6), { total: 27, reussis: 6, serie: 6 });
  noter(364, 364);
  assert.equal(o.calculerStats(d, 366).serie, 0, "31 décembre raté");
  d.jours["2028-01-01"] = { pompes: 99 };
  d.jours["2027-02-01"] = { pompes: "abc" };
  d.jours["2027-02-02"] = null;
  assert.equal(o.calculerStats(d, 366).total, 27 + 364, "valeurs étranges ignorées");
});

test("paliers et textes", async () => {
  const o = await outils();
  assert.deepEqual([1, 50, 51, 200, 301, 365].map(o.prochainPalier), [50, 50, 100, 200, 365, 365]);
  assert.equal(o.nomDeBase(1), "2027-01-01_jour-001");
  assert.equal(o.nomDeBase(365), "2027-12-31_jour-365");
  assert.equal(o.pluriel(1, "pompe"), "1 pompe");
  assert.equal(o.formaterTaille(1234567), "1,23 Go");
  assert.equal(o.cheminDepuisUrl("file:///a/mon%20film.mov"), "/a/mon film.mov");
  assert.equal(o.cheminDepuisUrl("/a/100%.mov"), "/a/100%.mov");
});

// ---------------- Menu : pompes ----------------

test("premier lancement : choix du stockage, retenu ensuite", async () => {
  const app = new Appareil();
  assert.match((await app.widget("2027-01-01T09:00", "small")).textes().join(), /Touche pour commencer/);
  assert.equal(app.ecritures, 0, "le widget n'écrit rien");
  await jouer(app, "2027-01-01T10:00", ["Annuler"]);
  assert.ok(!fs.existsSync(app.chemin("icloud", "Defi365")));
  await jouer(app, "2027-01-01T10:00", ["iCloud Drive", "+5 pompes", null]);
  await jouer(app, "2027-01-01T10:00", ["+5 pompes", null]);
  assert.equal(app.donnees("icloud").jours["2027-01-01"].pompes, 10);
});

test("iCloud désactivé : message clair, et on peut choisir l'iPhone ensuite", async () => {
  const app = new Appareil();
  app.icloudActif = false;
  const j = await jouer(app, "2027-01-01T10:00", ["iCloud Drive"]);
  assert.match(j.alertes.at(-1), /iCloud Drive n'est pas disponible/);
  await jouer(app, "2027-01-01T10:00", ["Sur cet iPhone", null]);
});

test("ajouts, nombre libre, objectif terminé, annulations", async () => {
  const app = await installe("2027-02-09T10:00"); // jour 40
  const jour = () => app.donnees().jours["2027-02-09"].pompes;
  await jouer(app, "2027-02-09T10:00", ["+5 pompes", "+10 pompes", "Nombre libre",
    { bouton: "Valider", texte: "abc" }, { bouton: "Valider", texte: "0" },
    { bouton: "Valider", texte: "7" }, null]);
  assert.equal(jour(), 22);
  await jouer(app, "2027-02-09T10:00", ["Objectif du jour terminé", null]);
  assert.equal(jour(), 40);
  await jouer(app, "2027-02-09T10:00", ["+25 pompes", "Objectif du jour terminé", null]);
  assert.equal(jour(), 65, "ne descend jamais le compteur");
  await jouer(app, "2027-02-09T10:00", ["Annuler le dernier", "Oui", "Annuler le dernier", "Oui",
    "Annuler le dernier", "Annuler", null]);
  assert.equal(jour(), 22);
  const j = await jouer(app, "2027-02-09T10:00", ["Annuler le dernier", "Oui", "Annuler le dernier",
    "Oui", "Annuler le dernier", "Oui", "Annuler le dernier", null]);
  assert.equal(jour(), 0);
  assert.match(j.alertes.at(-1), /Rien à annuler/);
});

test("corriger un jour passé, puis annuler la correction", async () => {
  const app = await installe("2027-03-01T10:00");
  await jouer(app, "2027-03-01T10:00", ["Corriger un jour", "Choisir une date",
    { date: "2027-02-10T12:00" }, { bouton: "Valider", texte: "41" },
    "Corriger un jour", "Hier", { bouton: "Valider", texte: "59" }, null]);
  assert.equal(app.donnees().jours["2027-02-10"].pompes, 41);
  assert.equal(app.donnees().jours["2027-02-28"].pompes, 59);
  const j = await jouer(app, "2027-03-01T10:00", ["Annuler le dernier", "Oui",
    "Corriger un jour", "Choisir une date", { date: "2027-03-05T12:00" }, null]);
  assert.equal(app.donnees().jours["2027-02-28"].pompes, 0);
  assert.match(j.alertes.at(-1), /Date impossible/);
});

test("menu resté ouvert après minuit : on demande le jour", async () => {
  const app = await installe("2027-01-10T23:50");
  const minuit = { alors: () => "2027-01-11T00:05" };
  await jouer(app, "2027-01-10T23:50", [minuit, "+5 pompes", "Jour 10", null]);
  assert.equal(app.donnees().jours["2027-01-10"].pompes, 5);
  assert.equal(app.donnees().jours["2027-01-11"], undefined);
});

test("avant et après le défi", async () => {
  const app = await installe("2026-12-20T10:00");
  let j = await jouer(app, "2026-12-20T10:00", [null]);
  assert.match(j.tableaux[0][0], /J-12/);
  assert.ok(!j.tableaux[0].some((l) => l.startsWith("+5")));
  await jouer(app, "2027-12-31T10:00", ["Objectif du jour terminé", null]);
  j = await jouer(app, "2028-01-01T10:00", ["Corriger un jour", "Hier",
    { bouton: "Valider", texte: "400" }, "Voir les 7", null, null]);
  assert.equal(app.donnees().jours["2027-12-31"].pompes, 400);
  assert.ok(!j.tableaux[0].some((l) => l.startsWith("+5")));
  assert.match(j.tableaux.find((t) => t[0].startsWith("Les 7"))[1], /Jour 365 : 400/);
  j = await jouer(app, "2028-03-01T10:00", [null]);
  assert.match(j.tableaux[0][0], /Défi terminé/);
});

// ---------------- Fichiers abîmés ----------------

test("fichier abîmé : la copie de secours revient, l'abîmé est gardé", async () => {
  const app = await installe();
  await jouer(app, "2027-01-02T10:00", ["+5 pompes", "+10 pompes", null]);
  fs.writeFileSync(fichier(app), '{"version":1,"jours":{"2027-');
  assert.match((await app.widget("2027-01-02T10:00", "small")).textes().join(), /JOUR 2,.*5/);
  const j = await jouer(app, "2027-01-02T10:00", [null]);
  assert.match(j.alertes[0], /Données réparées/);
  assert.equal(app.donnees().jours["2027-01-02"].pompes, 5);
  assert.ok(fs.readdirSync(app.chemin("local", "Defi365")).some((f) => /^abime_.*donnees/.test(f)));
});

test("deux fichiers abîmés : on récupère les jours lisibles, avec accord", async () => {
  const app = await installe();
  await jouer(app, "2027-01-01T10:00", ["+5 pompes", null]);
  await jouer(app, "2027-01-02T10:00", ["+10 pompes", null]);
  const texte = fs.readFileSync(fichier(app), "utf8");
  const coupe = texte.slice(0, texte.indexOf('"operations"') + 5);
  fs.writeFileSync(fichier(app), coupe);
  fs.writeFileSync(fichier(app, "defi365.secours.json"), "\0\0\0");
  assert.match((await app.widget("2027-01-02T10:00", "small")).textes().join(), /illisibles/);
  await jouer(app, "2027-01-02T10:00", ["Ne rien toucher"]);
  assert.equal(fs.readFileSync(fichier(app), "utf8"), coupe, "rien n'a changé");
  const j = await jouer(app, "2027-01-02T10:00", ["Continuer", null]);
  assert.match(j.alertes[0], /2 jours encore lisibles/);
  assert.equal(app.donnees().jours["2027-01-01"].pompes, 5);
  assert.equal(app.donnees().jours["2027-01-02"].pompes, 10);
  await jouer(app, "2027-01-02T10:00", ["+5 pompes", null]);
});

test("fichier disparu : jamais de remise à zéro sans accord", async () => {
  const app = await installe();
  await jouer(app, "2027-01-01T10:00", ["+5 pompes", null]);
  fs.unlinkSync(fichier(app));
  await jouer(app, "2027-01-01T10:00", [null]); // revient par la copie de secours
  fs.unlinkSync(fichier(app));
  fs.unlinkSync(fichier(app, "defi365.secours.json"));
  await jouer(app, "2027-01-01T10:00", ["Annuler"]);
  assert.ok(!fs.existsSync(fichier(app)));
});

test("iCloud hors ligne : rien n'est modifié", async () => {
  const app = new Appareil();
  await jouer(app, "2027-01-01T10:00", ["iCloud Drive", "+5 pompes", null]);
  const dossier = app.chemin("icloud", "Defi365");
  fs.renameSync(`${dossier}/defi365.json`, `${dossier}/.defi365.json.icloud`);
  app.telechargementEchoue = true;
  const avant = fs.readdirSync(dossier);
  const j = await jouer(app, "2027-01-01T10:00", []);
  assert.match(j.alertes[0], /Vérifie ta connexion/);
  assert.deepEqual(fs.readdirSync(dossier), avant);
  app.telechargementEchoue = false;
  await jouer(app, "2027-01-01T10:00", ["+5 pompes", null]);
  assert.equal(app.donnees("icloud").jours["2027-01-01"].pompes, 10);
});

test("réinstallation : les données iCloud existantes sont retrouvées", async () => {
  const app = new Appareil();
  await jouer(app, "2027-01-01T10:00", ["iCloud Drive", "+5 pompes", null]);
  fs.unlinkSync(app.chemin("biblio", "defi365-reglages.json"));
  await jouer(app, "2027-01-01T10:00", ["iCloud Drive (données trouvées)", "+5 pompes", null]);
  assert.equal(app.donnees("icloud").jours["2027-01-01"].pompes, 10);
});

// ---------------- Vidéos ----------------

test("vidéo reçue par Partager : rangée, renommée, original intact", async () => {
  const app = await installe();
  const source = app.fausseVideo("IMG 0001.MOV");
  const url = `file://${source.replace(" ", "%20")}`;
  const j = await jouer(app, "2027-01-01T10:00", ["Aujourd'hui"], { args: { fileURLs: [url] } });
  sansErreur(j);
  assert.deepEqual(app.videos(), ["2027-01-01_jour-001.MOV"]);
  assert.ok(fs.existsSync(source));
  assert.match(j.alertes.at(-1), /50 Ko.*\n.*total utilisé : 50 Ko/);
  assert.equal(app.donnees().jours["2027-01-01"].video.tailleKo, 50);
});

test("vidéo reçue par l'app Raccourcis, et photo refusée", async () => {
  const app = await installe();
  await jouer(app, "2027-01-01T10:00", ["Aujourd'hui"],
    { args: { shortcutParameter: app.fausseVideo("a.mp4") } });
  assert.deepEqual(app.videos(), ["2027-01-01_jour-001.mp4"]);
  const j = await jouer(app, "2027-01-01T10:00", [], { args: { fileURLs: [app.fausseVideo("b.jpg")] } });
  assert.match(j.alertes[0], /pas une vidéo reconnue/);
});

test("remplacement : confirmation, nouvelle extension, panne sans perte", async () => {
  const app = await installe();
  const ajouter = (nom, ko) => ["Ajouter ou remplacer", "Aujourd'hui", { fichier: app.fausseVideo(nom, ko) }, null];
  await jouer(app, "2027-01-01T10:00", ajouter("a.mov", 50));
  await jouer(app, "2027-01-01T10:00", ["Ajouter ou remplacer", "Aujourd'hui", "Annuler", null]);
  const remplacer = (nom, ko) => { const r = ajouter(nom, ko); r.splice(2, 0, "Remplacer"); return r; };

  app.panneCopie = true;
  const j = await jouer(app, "2027-01-01T10:00", remplacer("b.mp4", 80));
  assert.match(j.alertes.at(-1), /rien n'a été remplacé/);
  assert.deepEqual(app.videos(), ["2027-01-01_jour-001.mov"]);
  app.panneCopie = false;

  app.panneDeplacement = /jour-001\.mp4$/; // échoue juste après la mise de côté
  await jouer(app, "2027-01-01T10:00", remplacer("b.mp4", 80));
  assert.deepEqual(app.videos(), ["2027-01-01_jour-001.mov"]);
  app.panneDeplacement = null;

  sansErreur(await jouer(app, "2027-01-01T10:00", remplacer("b.mp4", 80)));
  assert.deepEqual(app.videos(), ["2027-01-01_jour-001.mp4"]);
  sansErreur(await jouer(app, "2027-01-01T10:00", remplacer("c.mp4", 90)));
  assert.equal(app.donnees().jours["2027-01-01"].video.tailleKo, 90);
  assert.deepEqual(app.videos(), ["2027-01-01_jour-001.mp4"]);
});

test("remplacement coupé net : l'ancienne vidéo revient au lancement", async () => {
  const app = await installe();
  await jouer(app, "2027-01-01T10:00", ["Ajouter ou remplacer", "Aujourd'hui", { fichier: app.fausseVideo("a.mov") }, null]);
  const d = app.chemin("local", "Defi365", "videos");
  fs.renameSync(`${d}/2027-01-01_jour-001.mov`, `${d}/2027-01-01_jour-001_ancienne.mov`);
  fs.writeFileSync(`${d}/2027-01-01_jour-001_en-cours.mp4`, "bout");
  await jouer(app, "2027-01-01T10:00", [null]);
  assert.ok(app.videos().includes("2027-01-01_jour-001.mov"));
});

test("jours sans vidéo, lecture, 7 derniers jours", async () => {
  const app = await installe("2027-01-09T10:00");
  let j = await jouer(app, "2027-01-09T10:00", ["Jours sans vidéo", "Jour 3",
    { fichier: app.fausseVideo("a.mov") }, "Jours sans vidéo", null, "Voir la vidéo", "Jour 3", "Lire", null]);
  sansErreur(j);
  assert.deepEqual(app.videos(), ["2027-01-03_jour-003.mov"]);
  const listes = j.tableaux.filter((t) => / sans vidéo \|/.test(t[0]));
  assert.deepEqual(listes.map((t) => t.length), [10, 9]);
  assert.match(listes[0][1], /Jour 9 \(aujourd'hui\)/);
  assert.match(j.lectures[0], /jour-003\.mov$/);
  j = await jouer(app, "2027-01-09T10:00", ["Voir les 7", null, null]);
  const sept = j.tableaux.find((t) => t[0].startsWith("Les 7"));
  assert.equal(sept.length, 8);
  assert.match(sept[1], /Jour 9/);
  assert.match(sept[7], /Jour 3 : 0 \/ 3 \| 3 janvier · vidéo ajoutée/);
});

test("vidéo restée dans iCloud : comptée, avec sa taille", async () => {
  const app = new Appareil();
  await jouer(app, "2027-01-01T10:00", ["iCloud Drive", "Ajouter ou remplacer", "Aujourd'hui",
    { fichier: app.fausseVideo("a.mov", 2500) }, null]);
  const d = app.chemin("icloud", "Defi365", "videos");
  fs.renameSync(`${d}/2027-01-01_jour-001.mov`, `${d}/.2027-01-01_jour-001.mov.icloud`);
  const j = await jouer(app, "2027-01-01T10:00", ["Voir la vidéo", "Jour 1", "Lire", null]);
  assert.match(j.tableaux[0].at(-1), /1 vidéo · 2,5 Mo/);
  assert.ok(fs.existsSync(j.lectures[0]), "téléchargée avant lecture");
});

test("copie vers un dossier pour le PC, puis mise à jour", async () => {
  const app = await installe();
  const copier = ["Copier vers un dossier", { fichier: app.chemin("usb") }, null];
  await jouer(app, "2027-01-01T10:00", ["Ajouter ou remplacer", "Aujourd'hui", { fichier: app.fausseVideo("a.mov") }, ...copier]);
  assert.ok(fs.existsSync(app.chemin("usb", "Defi365", "videos", "2027-01-01_jour-001.mov")));
  let j = await jouer(app, "2027-01-01T10:00", ["+5 pompes", "Copier vers un dossier", { fichier: app.chemin("usb", "Defi365") }, null]);
  assert.match(j.alertes.at(-1), /copiées : 0/);
  assert.equal(app.donnees("usb").jours["2027-01-01"].pompes, 5);
  j = await jouer(app, "2027-01-01T10:00", ["Copier vers un dossier", { fichier: app.chemin("local") }, null]);
  assert.match(j.alertes.at(-1), /déjà le dossier du défi/);
  assert.equal(app.videos().length, 1);
});

// ---------------- Widgets ----------------

test("widgets : contenu des trois tailles", async () => {
  const app = await installe("2027-02-09T10:00");
  await jouer(app, "2027-02-09T10:00", ["Corriger un jour", "Hier", { bouton: "Valider", texte: "39" },
    "+25 pompes", "Ajouter ou remplacer", "Aujourd'hui", { fichier: app.fausseVideo("a.mov") }, null]);
  const textes = async (f, q = "2027-02-09T10:00") => (await app.widget(q, f)).textes().join(" ");
  const avant = app.ecritures;
  assert.equal(await textes("small"), "JOUR 40 [video.fill] 25  / 40 Encore 15 pompes");
  assert.match(await textes("medium"), /TOTAL ANNUEL 64 sur 66\u202f795 Série 1 jour Palier 50 dans 10 j Vidéos 1 \/ 40/);
  assert.equal(await textes("accessoryCircular"), "15 à faire");
  assert.equal(app.ecritures, avant, "le widget n'écrit jamais");
  await jouer(app, "2027-02-09T10:00", ["Objectif du jour", null]);
  assert.match(await textes("small"), /Objectif atteint/);
  assert.equal(await textes("accessoryCircular"), "[checkmark]");
  assert.match(await textes("small", "2027-02-10T00:01"), /JOUR 41 \[video.slash\] 0  \/ 41/);
  assert.match(await textes("medium", "2027-02-19T10:00"), /Palier 50 aujourd'hui/);
  assert.match(await textes("small", "2026-12-31T10:00"), /J-1 /);
  assert.match(await textes("medium", "2028-01-01T10:00"), /Défi terminé 79 pompes 2 \/ 365/);
});
