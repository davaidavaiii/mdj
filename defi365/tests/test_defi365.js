// Lancer avec :  node --test defi365/tests/test_defi365.js
const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const { Appareil } = require("./faux_scriptable.js");

const FONCTIONS = "numeroDuJour, cleDuJour, numeroDeCle, dateEnFrancais, phaseDuDefi, "
  + "prochainRafraichissement, calculerStats, prochainPalier, donneesVides, formaterNombre, "
  + "OBJECTIF_ANNUEL, pluriel";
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
  assert.deepEqual([midi.getHours(), midi.getMinutes()], [12, 15]);
  const fini = o.prochainRafraichissement(new Date(2027, 2, 27, 12, 0), true);
  assert.deepEqual([fini.getDate(), fini.getHours(), fini.getMinutes()], [28, 0, 0]);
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
  assert.equal(o.pluriel(1, "pompe"), "1 pompe");
});

// ---------------- Menu : pompes ----------------

test("premier lancement : choix du stockage, retenu ensuite", async () => {
  const app = new Appareil();
  assert.match((await app.widget("2027-01-01T09:00", "small")).textes().join(), /Touche pour commencer/);
  assert.equal(app.ecritures, 0, "le widget n'écrit rien");
  await jouer(app, "2027-01-01T10:00", ["Annuler"]);
  assert.ok(!fs.existsSync(app.chemin("icloud", "Defi365")));
  await jouer(app, "2027-01-01T10:00", ["iCloud Drive", "+5 pompes"]);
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
  await jouer(app, "2027-02-09T10:00", ["Objectif du jour terminé"]);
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
  await jouer(app, "2027-12-31T10:00", ["Objectif du jour terminé"]);
  j = await jouer(app, "2028-01-01T10:00", ["Corriger un jour", "Hier",
    { bouton: "Valider", texte: "400" }, "Voir les 7", null, null]);
  assert.equal(app.donnees().jours["2027-12-31"].pompes, 400);
  assert.ok(!j.tableaux[0].some((l) => l.startsWith("+5")));
  assert.match(j.tableaux.find((t) => t[0].startsWith("Les 7"))[1], /Jour 365 : 400/);
  j = await jouer(app, "2028-03-01T10:00", [null]);
  assert.match(j.tableaux[0][0], /Défi terminé/);
});

test("1 pompe le jour 1 : le widget est prévenu et passe à 1/1", async () => {
  for (const geste of [["Objectif du jour terminé"], ["Nombre libre", { bouton: "Valider", texte: "1" }]]) {
    const app = await installe();
    assert.match((await app.widget("2027-01-01T10:00", "small")).textes().join(" "), /JOUR 1 0  \/ 1/);
    // Pas de null à la fin : le menu se ferme tout seul.
    const j = await jouer(app, "2027-01-01T10:00", geste);
    assert.match(j.alertes.at(-1), /Bravo/);
    assert.match(j.envois[0], /JOUR 1 1  \/ 1 Objectif atteint/);
    assert.match((await app.widget("2027-01-01T10:00", "small")).textes().join(" "), /JOUR 1 1  \/ 1/);
  }
});

test("minuit : passage au jour suivant, en silence depuis Raccourcis", async () => {
  const app = await installe();
  await jouer(app, "2027-01-01T20:00", ["Objectif du jour terminé"]);
  const soir = await app.widget("2027-01-01T23:59:59", "small");
  assert.match(soir.textes().join(" "), /JOUR 1 1  \/ 1/);
  assert.equal(soir.refreshAfterDate.getTime(), new Date("2027-01-02T00:00:05").getTime());
  const avant = fs.readFileSync(fichier(app), "utf8");
  for (const options of [{ config: { runsWithSiri: true } }, { args: { shortcutParameter: "minuit" } }]) {
    const j = await jouer(app, "2027-01-02T00:00:00", [], options);
    assert.match(j.envois[0], /JOUR 2 0  \/ 2 Encore 2 pompes/);
    assert.deepEqual([j.tableaux, j.alertes], [[], []]);
  }
  assert.equal(fs.readFileSync(fichier(app), "utf8"), avant, "les données ne changent pas");
});

test("menu laissé ouvert : le widget est déjà prévenu", async () => {
  const app = await installe("2027-02-09T10:00");
  let envoisAvantFermeture = null;
  const j = await jouer(app, "2027-02-09T10:00", ["+5 pompes",
    { alors: () => { envoisAvantFermeture = app.journal.envois.slice(); } }, null]);
  assert.match(envoisAvantFermeture[0], /5  \/ 40/);
  assert.ok(j.fini);
});

// ---------------- Rappels ----------------

const rappelsDu = (app, n) => [...app.rappels.values()]
  .filter((r) => r.identifier.startsWith(`defi365-${n}-`))
  .map((r) => `${r.nextTriggerDate.getHours()} h ${r.title}`);

test("rappels : 8 h, 12 h, 16 h et 20 h, mis à jour puis annulés", async () => {
  const app = await installe("2027-02-09T07:00"); // jour 40
  assert.deepEqual(rappelsDu(app, 40),
    [8, 12, 16, 20].map((h) => `${h} h Jour 40 : 40 pompes à faire`));
  assert.deepEqual(rappelsDu(app, 53).length, 4);
  assert.equal(app.rappels.size, 56);
  const un = app.rappels.get("defi365-40-8");
  assert.deepEqual([un.sound, un.openURL], ["default", "scriptable:///run/defi365"]);

  // À 13 h, 25 pompes : restent 16 h et 20 h, avec le bon nombre.
  app.programmations = 0;
  app.rappels.delete("defi365-40-8"); // déjà partis
  app.rappels.delete("defi365-40-12");
  app.affiches.set("defi365-40-12", { identifier: "defi365-40-12" });
  let j = await jouer(app, "2027-02-09T13:00", ["+25 pompes", null]);
  assert.deepEqual(rappelsDu(app, 40), [16, 20].map((h) => `${h} h Jour 40 : encore 15 pompes`));
  assert.equal(app.programmations, 2, "les autres jours ne sont pas reprogrammés");
  assert.equal(app.affiches.size, 0);
  assert.match(j.tableaux.at(-1).find((l) => l.startsWith("Rappels")),
    /8 h, 12 h, 16 h, 20 h \| Prochain : 9 février à 16 h/);

  // Objectif atteint : plus rien aujourd'hui, demain reste prévu.
  await jouer(app, "2027-02-09T14:00", ["Objectif du jour terminé"]);
  assert.deepEqual(rappelsDu(app, 40), []);
  assert.equal(rappelsDu(app, 41).length, 4);

  // Annuler remet les rappels restants.
  await jouer(app, "2027-02-09T14:00", ["Annuler le dernier", "Oui", null]);
  assert.equal(rappelsDu(app, 40).length, 2);
});

test("rappels : prolongés à minuit, et les autres scripts sont respectés", async () => {
  const app = await installe("2027-02-09T07:00");
  app.rappels.set("autre-script", { identifier: "autre-script" });
  await jouer(app, "2027-02-10T00:00", [], { config: { runsWithSiri: true } });
  assert.deepEqual([rappelsDu(app, 40).length, rappelsDu(app, 41).length, rappelsDu(app, 54).length], [0, 4, 4]);
  assert.ok(app.rappels.has("autre-script"));
});

test("rappels : heure d'été, fin du défi et notifications refusées", async () => {
  const fuseau = process.env.TZ;
  try {
    process.env.TZ = "Europe/Paris";
    const ete = await installe("2027-03-27T07:00"); // passage à l'heure d'été le 28
    for (const n of [86, 87, 88]) assert.match(rappelsDu(ete, n)[0], /^8 h/);
  } finally {
    if (fuseau === undefined) delete process.env.TZ; else process.env.TZ = fuseau;
  }
  const fin = await installe("2027-12-30T21:00");
  assert.equal(fin.rappels.size, 4, "seulement le 31 décembre");
  await jouer(fin, "2028-01-01T09:00", [null]);
  assert.equal(fin.rappels.size, 0);

  const refus = new Appareil();
  refus.notificationsRefusees = true;
  const j = await jouer(refus, "2027-01-02T10:00", ["Sur cet iPhone", "Objectif du jour terminé"]);
  assert.equal(refus.donnees().jours["2027-01-02"].pompes, 2);
  assert.match(j.tableaux[0].find((l) => l.startsWith("Rappels")), /Réglages > Notifications/);
});

// ---------------- Fichiers abîmés ----------------

test("fichier abîmé : la copie de secours revient, l'abîmé est gardé", async () => {
  const app = await installe();
  await jouer(app, "2027-01-02T10:00", ["+5 pompes"]);
  await jouer(app, "2027-01-02T10:00", ["+10 pompes", null]);
  fs.writeFileSync(fichier(app), '{"version":1,"jours":{"2027-');
  assert.match((await app.widget("2027-01-02T10:00", "small")).textes().join(), /JOUR 2,.*5/);
  const j = await jouer(app, "2027-01-02T10:00", [null]);
  assert.match(j.alertes[0], /Données réparées/);
  assert.equal(app.donnees().jours["2027-01-02"].pompes, 5);
  assert.ok(fs.readdirSync(app.chemin("local", "Defi365")).some((f) => /^abime_.*donnees/.test(f)));
});

test("deux fichiers abîmés : on récupère les jours lisibles, avec accord", async () => {
  const app = await installe();
  await jouer(app, "2027-01-01T10:00", ["+5 pompes"]);
  await jouer(app, "2027-01-02T10:00", ["+10 pompes"]);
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
  await jouer(app, "2027-01-01T10:00", ["+5 pompes"]);
  fs.unlinkSync(fichier(app));
  await jouer(app, "2027-01-01T10:00", [null]); // revient par la copie de secours
  fs.unlinkSync(fichier(app));
  fs.unlinkSync(fichier(app, "defi365.secours.json"));
  await jouer(app, "2027-01-01T10:00", ["Annuler"]);
  assert.ok(!fs.existsSync(fichier(app)));
});

test("iCloud hors ligne : rien n'est modifié", async () => {
  const app = new Appareil();
  await jouer(app, "2027-01-01T10:00", ["iCloud Drive", "+5 pompes"]);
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
  await jouer(app, "2027-01-01T10:00", ["iCloud Drive", "+5 pompes"]);
  fs.unlinkSync(app.chemin("biblio", "defi365-reglages.json"));
  await jouer(app, "2027-01-01T10:00", ["iCloud Drive (données trouvées)", "+5 pompes", null]);
  assert.equal(app.donnees("icloud").jours["2027-01-01"].pompes, 10);
});

// ---------------- Consulter ----------------

test("7 derniers jours : réussis grâce aux pompes seules", async () => {
  const app = await installe("2027-01-09T10:00");
  await jouer(app, "2027-01-09T10:00", ["Objectif du jour terminé"]);
  const j = await jouer(app, "2027-01-09T10:00", ["Voir les 7", null, null]);
  const sept = j.tableaux.find((l) => l[0].startsWith("Les 7"));
  assert.equal(sept.length, 8);
  assert.equal(sept[1], "✅ Jour 9 : 9 / 9 | 9 janvier");
  assert.equal(sept[7], "▫️ Jour 3 : 0 / 3 | 3 janvier");
});

test("aucune trace de vidéo, et rien n'est effacé d'une ancienne version", async () => {
  const app = await installe();
  const video = app.chemin("local", "Defi365", "videos", "2027-01-01_jour-001.mov");
  fs.mkdirSync(app.chemin("local", "Defi365", "videos"));
  fs.writeFileSync(video, "film");
  const donnees = app.donnees();
  donnees.jours["2027-01-01"] = { pompes: 1, video: { fichier: "2027-01-01_jour-001.mov" } };
  fs.writeFileSync(fichier(app), JSON.stringify(donnees));
  const j = await jouer(app, "2027-01-01T10:00", ["+5 pompes", null]);
  assert.ok(!/vidéo/i.test(JSON.stringify([j.tableaux, j.alertes])));
  for (const f of ["small", "medium"]) {
    assert.ok(!/vid/i.test((await app.widget("2027-01-01T10:00", f)).textes().join()));
  }
  assert.ok(fs.existsSync(video));
  assert.equal(app.donnees().jours["2027-01-01"].video.fichier, "2027-01-01_jour-001.mov");
  assert.equal(app.donnees().jours["2027-01-01"].pompes, 6);
});

// ---------------- Widgets ----------------

test("widgets : contenu des trois tailles", async () => {
  const app = await installe("2027-02-09T10:00");
  await jouer(app, "2027-02-09T10:00", ["Corriger un jour", "Hier", { bouton: "Valider", texte: "39" },
    "+25 pompes", null]);
  const textes = async (f, q = "2027-02-09T10:00") => (await app.widget(q, f)).textes().join(" ");
  const avant = app.ecritures;
  assert.equal(await textes("small"), "JOUR 40 25  / 40 Encore 15 pompes");
  assert.match(await textes("medium"), /TOTAL ANNUEL 64 sur 66\u202f795 Série 1 jour Palier 50 dans 10 j$/);
  assert.equal(await textes("accessoryCircular"), "15 à faire");
  assert.equal(app.ecritures, avant, "le widget n'écrit jamais");
  await jouer(app, "2027-02-09T10:00", ["Objectif du jour"]);
  assert.match(await textes("small"), /Objectif atteint/);
  assert.equal(await textes("accessoryCircular"), "[checkmark]");
  assert.match(await textes("small", "2027-02-10T00:01"), /JOUR 41 0  \/ 41/);
  assert.match(await textes("medium", "2027-02-19T10:00"), /Palier 50 aujourd'hui/);
  assert.match(await textes("small", "2026-12-31T10:00"), /J-1 /);
  assert.match(await textes("medium", "2028-01-01T10:00"), /Défi terminé 79 pompes 2 \/ 365/);
});
