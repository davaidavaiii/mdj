// Variables used by Scriptable.
// These must be at the very top of the file. Do not edit.
// icon-color: orange; icon-glyph: dumbbell;

// ============================================================
//  DÉFI 365 : 1 pompe le 1er janvier 2027, 365 le 31 décembre.
//
//  Ce fichier fait tout :
//   - sur l'écran d'accueil ou verrouillé, il dessine le widget ;
//   - quand tu touches le widget, il ouvre le menu ;
//   - lancé à minuit par l'app Raccourcis, il passe au jour suivant ;
//   - il programme les rappels de la journée (notifications).
//
//  Une journée est réussie quand les pompes sont faites.
//
//  Plan : 1. Réglages   2. Dates      3. Calculs   4. Sauvegarde
//         5. Widget     6. Rappels    7. Fenêtres  8. Menu
//         9. Démarrage
// ============================================================


// ============================================================
//  1. RÉGLAGES
// ============================================================

const ANNEE = 2027;
const NB_JOURS = 365;
const OBJECTIF_ANNUEL = 66795; // 1 + 2 + 3 + ... + 365
const PALIERS = [50, 100, 200, 300, 365];
const HEURES_RAPPEL = [8, 12, 16, 20]; // heures des notifications
const JOURS_DE_RAPPELS = 14; // programmés à l'avance (iOS en garde 64 au plus)
const MAX_POMPES_PAR_JOUR = 10000; // évite les fautes de frappe
const MAX_ANNULATIONS = 200; // nombre d'actions que l'on peut annuler

const NOM_DOSSIER = "Defi365";
const NOM_DONNEES = "defi365.json";
const NOM_SECOURS = "defi365.secours.json"; // copie de la version précédente
const NOM_REGLAGES = "defi365-reglages.json"; // retient : local ou iCloud

const ORANGE = new Color("#FF9F0A");
const VERT = new Color("#30D158");
const BLANC = new Color("#FFFFFF");
const GRIS = new Color("#98989F");
const GRIS_FONCE = new Color("#3A3A3C");

const MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet",
  "août", "septembre", "octobre", "novembre", "décembre"];
const MOIS_COURTS = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.",
  "août", "sept.", "oct.", "nov.", "déc."];


// ============================================================
//  2. DATES
//  Chaque jour a un numéro : 1 = 1er janvier, 365 = 31 décembre.
//  On compte des jours du calendrier, jamais des heures : le
//  changement d'heure (journées de 23 h ou 25 h) ne change rien.
// ============================================================

/** Numéro du jour. 0 ou moins : avant le défi. Plus de 365 : après. */
function numeroDuJour(date) {
  const jour = Date.UTC(date.getFullYear(), date.getMonth(), date.getDate());
  return Math.round((jour - Date.UTC(ANNEE, 0, 1)) / 86400000) + 1;
}

/** Date écrite "2027-01-31" : sert de clé dans la sauvegarde. */
function cleDuJour(numero) {
  return new Date(Date.UTC(ANNEE, 0, numero)).toISOString().slice(0, 10);
}

/** L'inverse : "2027-01-31" donne 31. */
function numeroDeCle(cle) {
  const [annee, mois, jour] = cle.split("-").map(Number);
  return numeroDuJour(new Date(annee, mois - 1, jour, 12));
}

/** "avant", "pendant" ou "apres" le défi. */
function phaseDuDefi(numero) {
  if (numero < 1) return "avant";
  return numero > NB_JOURS ? "apres" : "pendant";
}

/** "1er janvier" ou, en version courte, "1er janv.". */
function dateEnFrancais(numero, court = false) {
  const date = new Date(Date.UTC(ANNEE, 0, numero));
  const jour = date.getUTCDate();
  const mois = (court ? MOIS_COURTS : MOIS)[date.getUTCMonth()];
  return `${jour === 1 ? "1er" : jour} ${mois}`;
}

/** Date du téléphone correspondant à un numéro de jour (à midi). */
function dateLocale(numero) {
  return new Date(ANNEE, 0, numero, 12, 0, 0);
}

/**
 * Quand redessiner le widget : dans 15 min tant qu'il reste des pompes, et
 * toujours à minuit. Une fois l'objectif atteint, on ne demande plus rien
 * avant minuit : iOS limite le nombre de mises à jour par jour, autant les
 * garder pour le changement de jour.
 */
function prochainRafraichissement(maintenant, termine) {
  const apresMinuit = new Date(maintenant.getFullYear(), maintenant.getMonth(),
    maintenant.getDate() + 1, 0, 0, 5);
  if (termine) return apresMinuit;
  const bientot = new Date(maintenant.getTime() + 15 * 60 * 1000);
  return bientot < apresMinuit ? bientot : apresMinuit;
}


// ============================================================
//  3. CALCULS
// ============================================================

/** Pompes faites un jour donné (0 si rien n'est noté). */
function pompesDuJour(donnees, numero) {
  const jour = donnees.jours[cleDuJour(numero)];
  const pompes = jour ? jour.pompes : 0;
  return Number.isInteger(pompes) && pompes > 0 ? pompes : 0;
}

/** L'objectif du jour N est de N pompes. */
function estReussi(donnees, numero) {
  return pompesDuJour(donnees, numero) >= numero;
}

/** Total, jours réussis et série en cours. */
function calculerStats(donnees, aujourdhui) {
  let total = 0;
  let reussis = 0;
  for (let n = 1; n <= NB_JOURS; n++) {
    total += pompesDuJour(donnees, n);
    if (estReussi(donnees, n)) reussis++;
  }

  // La série remonte à partir d'aujourd'hui. Si la journée n'est pas
  // encore réussie, la série d'hier tient toujours : on part d'hier.
  let n = Math.min(aujourdhui, NB_JOURS);
  if (phaseDuDefi(aujourdhui) === "pendant" && !estReussi(donnees, n)) n--;
  let serie = 0;
  while (n >= 1 && estReussi(donnees, n)) {
    serie++;
    n--;
  }
  return { total, reussis, serie };
}

/** Prochain jour symbolique : 50, 100, 200, 300 ou 365 pompes. */
function prochainPalier(numero) {
  return PALIERS.find((palier) => palier >= numero) || null;
}

/** 66795 devient "66 795". */
function formaterNombre(nombre) {
  return String(nombre).replace(/\B(?=(\d{3})+$)/g, "\u202f");
}

/** "1 pompe", "2 pompes". */
function pluriel(nombre, mot) {
  return `${formaterNombre(nombre)} ${mot}${nombre > 1 ? "s" : ""}`;
}


// ============================================================
//  4. SAUVEGARDE
//  Dossier Defi365 :
//    defi365.json           les données
//    defi365.secours.json   la version précédente
// ============================================================

// ---- Choix du stockage (gardé à part, sur l'iPhone) ----

function cheminReglages() {
  const fm = FileManager.local();
  return fm.joinPath(fm.libraryDirectory(), NOM_REGLAGES);
}

function lireReglages() {
  try {
    const reglages = JSON.parse(FileManager.local().readString(cheminReglages()));
    return ["local", "icloud"].includes(reglages.stockage) ? reglages : null;
  } catch (erreur) {
    return null; // premier lancement, ou réglage illisible : on redemandera
  }
}

function ecrireReglages(reglages) {
  FileManager.local().writeString(cheminReglages(), JSON.stringify(reglages));
}

/** Prépare l'accès au dossier Defi365, sans rien créer. */
function ouvrirStockage(type) {
  try {
    const fm = type === "icloud" ? FileManager.iCloud() : FileManager.local();
    return { type, fm, dossier: fm.joinPath(fm.documentsDirectory(), NOM_DOSSIER) };
  } catch (erreur) {
    throw new Error("iCloud Drive n'est pas disponible. Active-le dans Réglages > "
      + "ton nom > iCloud, et autorise Scriptable.");
  }
}

function creerDossier(stockage) {
  if (!stockage.fm.fileExists(stockage.dossier)) {
    stockage.fm.createDirectory(stockage.dossier, true);
  }
}

/**
 * Contenu d'un dossier. Quand iCloud a retiré un fichier de l'iPhone pour
 * gagner de la place, il peut apparaître sous la forme ".nom.icloud" :
 * on retrouve alors son vrai nom.
 */
function listerDossier(stockage, dossier) {
  if (!stockage.fm.fileExists(dossier)) return [];
  return stockage.fm.listContents(dossier).map((nomSurDisque) => {
    const fantome = /^\.(.+)\.icloud$/.exec(nomSurDisque);
    return { nom: fantome ? fantome[1] : nomSurDisque, fantome: Boolean(fantome) };
  });
}

// ---- Lecture ----

function donneesVides() {
  return { version: 1, annee: ANNEE, jours: {}, operations: [] };
}

/** Transforme le texte du fichier en données, ou null s'il est abîmé. */
function analyserDonnees(texte) {
  try {
    const donnees = JSON.parse(texte);
    const estObjet = (x) => x !== null && typeof x === "object" && !Array.isArray(x);
    if (!estObjet(donnees) || !estObjet(donnees.jours)) return null;
    if (!Array.isArray(donnees.operations)) donnees.operations = [];
    return donnees;
  } catch (erreur) {
    return null;
  }
}

/** Récupère ce qui reste lisible dans un fichier abîmé, jour par jour. */
function recupererJours(texte) {
  const donnees = donneesVides();
  const motif = /"(\d{4}-\d\d-\d\d)"\s*:\s*\{\s*"pompes"\s*:\s*(\d+)(?=\s*[,}])/g;
  for (const [, cle, pompes] of String(texte || "").matchAll(motif)) {
    donnees.jours[cle] = { pompes: Number(pompes) };
  }
  return donnees;
}

/** Lit un fichier. etat : "absent", "ok" ou "abime". */
async function lireFichier(stockage, nom) {
  const existe = listerDossier(stockage, stockage.dossier).some((f) => f.nom === nom);
  if (!existe) return { etat: "absent" };

  const chemin = stockage.fm.joinPath(stockage.dossier, nom);
  if (stockage.type === "icloud") {
    try {
      await stockage.fm.downloadFileFromiCloud(chemin);
    } catch (erreur) {
      // Pas de réseau n'est pas un fichier abîmé : on s'arrête sans rien changer.
      throw new Error("Tes données sont dans iCloud et n'ont pas pu être "
        + "téléchargées. Vérifie ta connexion puis réessaie.");
    }
  }
  let texte = null;
  try {
    texte = stockage.fm.readString(chemin);
  } catch (erreur) {
    console.warn(`Lecture impossible de ${nom} : ${erreur}`);
  }
  const donnees = analyserDonnees(texte);
  return { etat: donnees ? "ok" : "abime", texte, donnees };
}

/**
 * Lit les données sans jamais écrire (le widget s'en sert aussi).
 *  "ok"          tout va bien
 *  "secours"     fichier abîmé ou absent, mais la copie de secours est bonne
 *  "abime"       rien d'intact ; donnees contient les jours récupérables
 *  "introuvable" les données existaient, et le fichier a disparu
 *  "nouveau"     premier lancement
 */
async function charger(stockage) {
  const principal = await lireFichier(stockage, NOM_DONNEES);
  if (principal.etat === "ok") return principal;

  const secours = await lireFichier(stockage, NOM_SECOURS);
  if (secours.etat === "ok") return { ...secours, etat: "secours" };

  if (principal.etat === "abime" || secours.etat === "abime") {
    const donnees = recupererJours(secours.texte);
    Object.assign(donnees.jours, recupererJours(principal.texte).jours);
    return { etat: "abime", donnees };
  }
  const reglages = lireReglages();
  const dejaUtilise = Boolean(reglages && reglages.dejaUtilise);
  return { etat: dejaUtilise ? "introuvable" : "nouveau", donnees: donneesVides() };
}

// ---- Écriture ----

/**
 * Écrit les données, puis les relit pour vérifier. La version précédente
 * est d'abord copiée dans le fichier de secours : même si l'iPhone s'éteint
 * pendant l'écriture, un des deux fichiers reste bon.
 */
function enregistrer(stockage, donnees, textePrecedent) {
  creerDossier(stockage);
  const fm = stockage.fm;
  const chemin = fm.joinPath(stockage.dossier, NOM_DONNEES);
  if (textePrecedent) {
    fm.writeString(fm.joinPath(stockage.dossier, NOM_SECOURS), textePrecedent);
  }
  const texte = JSON.stringify(donnees, null, 1);
  fm.writeString(chemin, texte);
  if (fm.readString(chemin) !== texte) {
    throw new Error("La sauvegarde n'a pas pu être vérifiée. Il ne reste "
      + "peut-être plus de place sur l'iPhone.");
  }
}

/** Relit le fichier, applique un changement, puis enregistre. */
async function modifier(stockage, changement) {
  const lecture = await charger(stockage);
  if (lecture.etat !== "ok") {
    throw new Error("Les données ont besoin d'être réparées. Relance le script.");
  }
  const resultat = changement(lecture.donnees);
  enregistrer(stockage, lecture.donnees, lecture.texte);
  return resultat;
}

/** Garde une copie des fichiers abîmés avant toute réparation. */
function mettreDeCoteFichiersAbimes(stockage) {
  const fm = stockage.fm;
  const date = new Date().toISOString().slice(0, 19).replace(/[:T]/g, "-");
  for (const nom of [NOM_DONNEES, NOM_SECOURS]) {
    const chemin = fm.joinPath(stockage.dossier, nom);
    if (!fm.fileExists(chemin)) continue;
    const suffixe = nom === NOM_SECOURS ? "secours" : "donnees";
    fm.copy(chemin, fm.joinPath(stockage.dossier, `abime_${date}_${suffixe}.json`));
  }
}

// ---- Changements possibles ----

/** Fiche d'un jour, créée si besoin. */
function ficheDuJour(donnees, numero) {
  const cle = cleDuJour(numero);
  const fiche = donnees.jours[cle];
  if (!fiche || typeof fiche !== "object") donnees.jours[cle] = { pompes: 0 };
  return donnees.jours[cle];
}

/** Note le nombre de pompes d'un jour et retient l'ancien pour l'annulation. */
function definirPompes(donnees, numero, pompes, type) {
  const avant = pompesDuJour(donnees, numero);
  if (pompes === avant) return;
  ficheDuJour(donnees, numero).pompes = pompes;
  donnees.operations.push({
    type, jour: cleDuJour(numero), avant, apres: pompes, quand: new Date().toISOString(),
  });
  donnees.operations = donnees.operations.slice(-MAX_ANNULATIONS);
}

function ajouterPompes(donnees, numero, nombre) {
  definirPompes(donnees, numero, pompesDuJour(donnees, numero) + nombre, "ajout");
}

/** Revient à l'état d'avant la dernière action. */
function annulerDerniere(donnees) {
  const operation = donnees.operations.pop();
  if (operation) {
    ficheDuJour(donnees, numeroDeCle(operation.jour)).pompes = operation.avant;
  }
  return operation;
}


// ============================================================
//  5. WIDGET
// ============================================================

/** Ajoute un texte à un widget ou à une pile. */
function ecrire(parent, texte, police, couleur) {
  const element = parent.addText(texte);
  element.font = police;
  element.textColor = couleur;
  element.lineLimit = 1;
  element.minimumScaleFactor = 0.5; // rétrécit plutôt que de couper
  return element;
}

function dessinerSymbole(parent, nom, taille, couleur) {
  const symbole = SFSymbol.named(nom);
  if (!symbole) return;
  const image = parent.addImage(symbole.image);
  image.imageSize = new Size(taille, taille);
  image.tintColor = couleur;
}

/** Barre de progression. part va de 0 à 1. */
function dessinerBarre(parent, part, couleur) {
  const largeur = 300;
  const hauteur = 18;
  const dessin = new DrawContext();
  dessin.size = new Size(largeur, hauteur);
  dessin.opaque = false;
  dessin.respectScreenScale = true;
  const remplir = (longueur, teinte) => {
    const forme = new Path();
    forme.addRoundedRect(new Rect(0, 0, longueur, hauteur), hauteur / 2, hauteur / 2);
    dessin.addPath(forme);
    dessin.setFillColor(teinte);
    dessin.fillPath();
  };
  remplir(largeur, GRIS_FONCE);
  // Un minimum de largeur garde les bouts bien ronds.
  if (part > 0) remplir(Math.max(hauteur, largeur * Math.min(part, 1)), couleur);
  parent.addImage(dessin.getImage());
}

/** Partie commune au petit et au moyen widget : la journée en cours. */
function dessinerJournee(pile, infos) {
  const { numero, pompes } = infos;
  const atteint = pompes >= numero;
  const couleur = atteint ? VERT : ORANGE;

  ecrire(pile, `JOUR ${numero}`, Font.boldSystemFont(13), couleur);

  pile.addSpacer();
  const nombres = pile.addStack();
  nombres.bottomAlignContent();
  ecrire(nombres, formaterNombre(pompes), Font.boldRoundedSystemFont(38), BLANC);
  ecrire(nombres, ` / ${numero}`, Font.semiboldRoundedSystemFont(18), GRIS);
  ecrire(pile, atteint ? "Objectif atteint !" : `Encore ${pluriel(numero - pompes, "pompe")}`,
    Font.mediumSystemFont(12), atteint ? VERT : GRIS);

  pile.addSpacer();
  dessinerBarre(pile, pompes / numero, couleur);
}

/** Une ligne "libellé ........ valeur" du widget moyen. */
function dessinerLigne(pile, libelle, valeur, couleur) {
  const ligne = pile.addStack();
  ligne.centerAlignContent();
  ecrire(ligne, libelle, Font.systemFont(12), GRIS);
  ligne.addSpacer(6);
  ligne.addSpacer();
  ecrire(ligne, valeur, Font.semiboldRoundedSystemFont(13), couleur);
}

/** Message centré : avant le défi, après, ou en cas de souci. */
function dessinerMessage(widget, titre, lignes, couleur) {
  widget.addSpacer();
  const titreTexte = ecrire(widget, titre, Font.boldRoundedSystemFont(20), couleur);
  titreTexte.centerAlignText();
  widget.addSpacer(6);
  for (const ligne of lignes) {
    const texte = ecrire(widget, ligne, Font.mediumSystemFont(12), BLANC);
    texte.lineLimit = 2;
    texte.centerAlignText();
  }
  widget.addSpacer();
}

function dessinerPetit(widget, infos) {
  dessinerJournee(widget, infos);
}

function dessinerMoyen(widget, infos) {
  const { numero, stats } = infos;
  const colonnes = widget.addStack();

  const gauche = colonnes.addStack();
  gauche.layoutVertically();
  gauche.size = new Size(122, 0);
  dessinerJournee(gauche, infos);

  colonnes.addSpacer(18);

  const droite = colonnes.addStack();
  droite.layoutVertically();
  const palier = prochainPalier(numero);
  const attente = palier === numero ? "aujourd'hui !" : `dans ${palier - numero} j`;
  ecrire(droite, "TOTAL ANNUEL", Font.boldSystemFont(10), GRIS);
  ecrire(droite, formaterNombre(stats.total), Font.boldRoundedSystemFont(22), BLANC);
  ecrire(droite, `sur ${formaterNombre(OBJECTIF_ANNUEL)}`, Font.systemFont(11), GRIS);
  droite.addSpacer();
  dessinerLigne(droite, "Série", pluriel(stats.serie, "jour"), stats.serie ? ORANGE : GRIS);
  droite.addSpacer(4);
  dessinerLigne(droite, `Palier ${palier}`, attente, BLANC);
}

/** Écran verrouillé : pompes restantes, ou une coche. */
function dessinerCirculaire(widget, infos) {
  widget.addAccessoryWidgetBackground = true;
  const centrer = (texte, taille) => {
    ecrire(widget, texte, Font.boldRoundedSystemFont(taille), BLANC).centerAlignText();
  };
  const coche = () => {
    const ligne = widget.addStack();
    ligne.addSpacer();
    dessinerSymbole(ligne, "checkmark", 26, BLANC);
    ligne.addSpacer();
  };
  if (!infos) {
    centrer("?", 24);
  } else if (infos.phase === "avant") {
    centrer(`J-${1 - infos.numero}`, 18);
  } else if (infos.phase === "apres" || infos.pompes >= infos.numero) {
    coche();
  } else {
    centrer(String(infos.numero - infos.pompes), 24);
    centrer("à faire", 9);
  }
}

/** Rassemble tout ce que le widget affiche. */
async function rassemblerInfos(stockage, maintenant) {
  const lecture = await charger(stockage);
  const numero = numeroDuJour(maintenant);
  const phase = phaseDuDefi(numero);
  return {
    etat: lecture.etat,
    donnees: lecture.donnees,
    numero,
    phase,
    pompes: phase === "pendant" ? pompesDuJour(lecture.donnees, numero) : 0,
    stats: calculerStats(lecture.donnees, numero),
  };
}

/** Fabrique le widget. Ne modifie jamais les données. */
async function construireWidget(famille) {
  const maintenant = new Date();
  const widget = new ListWidget();
  const circulaire = String(famille).startsWith("accessory");
  let infos = null;
  let probleme = null;
  try {
    const reglages = lireReglages();
    if (!reglages) {
      probleme = "Touche pour commencer";
    } else {
      infos = await rassemblerInfos(ouvrirStockage(reglages.stockage), maintenant);
      if (["abime", "introuvable"].includes(infos.etat)) {
        probleme = "Données illisibles : touche pour réparer";
        infos = null;
      }
    }
  } catch (erreur) {
    console.error(String(erreur));
    probleme = "Données indisponibles : touche pour voir";
  }

  const termine = Boolean(infos && (infos.phase !== "pendant" || infos.pompes >= infos.numero));
  widget.refreshAfterDate = prochainRafraichissement(maintenant, termine);

  if (circulaire) {
    dessinerCirculaire(widget, infos);
    return widget;
  }

  const fond = new LinearGradient();
  fond.colors = [new Color("#242426"), new Color("#0C0C0D")];
  fond.locations = [0, 1];
  widget.backgroundGradient = fond;
  widget.setPadding(14, 14, 14, 14);

  if (!infos) {
    dessinerMessage(widget, "Défi 365", [probleme], ORANGE);
  } else if (infos.phase === "avant") {
    dessinerMessage(widget, `J-${1 - infos.numero}`,
      [`Le défi commence le 1er janvier ${ANNEE}`], ORANGE);
  } else if (infos.phase === "apres") {
    dessinerMessage(widget, "Défi terminé", [
      pluriel(infos.stats.total, "pompe"),
      `${infos.stats.reussis} / ${NB_JOURS} jours réussis`,
    ], infos.stats.reussis === NB_JOURS ? VERT : ORANGE);
  } else if (famille === "small") {
    dessinerPetit(widget, infos);
  } else {
    dessinerMoyen(widget, infos);
  }
  return widget;
}


// ============================================================
//  6. RAPPELS (notifications)
//  Ils sont programmés à l'avance : l'iPhone les envoie à l'heure, même
//  si Scriptable est fermé. Ceux d'aujourd'hui s'annulent dès que
//  l'objectif est atteint.
// ============================================================

const PREFIXE_RAPPEL = "defi365-"; // pour ne jamais toucher aux autres scripts

/** Liste des rappels à prévoir à partir de maintenant. */
function rappelsAPrevoir(donnees, maintenant) {
  const aujourdhui = numeroDuJour(maintenant);
  const premier = Math.max(1, aujourdhui);
  const dernier = Math.min(NB_JOURS, premier + JOURS_DE_RAPPELS - 1);
  const rappels = [];
  for (let n = premier; n <= dernier; n++) {
    if (estReussi(donnees, n)) continue;
    const faites = pompesDuJour(donnees, n);
    for (const heure of HEURES_RAPPEL) {
      const date = new Date(ANNEE, 0, n, heure, 0, 0);
      if (date <= maintenant) continue;
      rappels.push({
        identifiant: `${PREFIXE_RAPPEL}${n}-${heure}`,
        titre: faites ? `Jour ${n} : encore ${pluriel(n - faites, "pompe")}`
          : `Jour ${n} : ${pluriel(n, "pompe")} à faire`,
        date,
      });
    }
  }
  return rappels;
}

/**
 * Programme, corrige ou annule les rappels selon les pompes notées.
 * Renvoie le prochain rappel, ou null si aucun n'a pu être programmé.
 */
async function mettreAJourRappels(stockage) {
  try {
    const { etat, donnees } = await charger(stockage);
    if (!["ok", "secours"].includes(etat)) return null;
    const rappels = rappelsAPrevoir(donnees, new Date());
    const voulus = new Set(rappels.map((rappel) => rappel.identifiant));
    const lien = URLScheme.forRunningScript(); // toucher le rappel ouvre le menu
    const estANous = (notification) => String(notification.identifier).startsWith(PREFIXE_RAPPEL);

    const prevus = new Map((await Notification.allPending()).filter(estANous)
      .map((notification) => [notification.identifier, notification]));
    const inutiles = [...prevus.keys()].filter((identifiant) => !voulus.has(identifiant));
    if (inutiles.length) await Notification.removePending(inutiles);

    // Les anciens rappels encore affichés n'ont plus d'intérêt.
    const affiches = (await Notification.allDelivered()).filter(estANous);
    if (affiches.length) {
      await Notification.removeDelivered(affiches.map((notification) => notification.identifier));
    }

    for (const rappel of rappels) {
      const prevu = prevus.get(rappel.identifiant);
      if (prevu && prevu.title === rappel.titre && prevu.openURL === lien) continue;
      const notification = new Notification();
      notification.identifier = rappel.identifiant;
      notification.title = rappel.titre;
      notification.body = "Touche pour noter tes pompes.";
      notification.sound = "default";
      notification.threadIdentifier = "defi365";
      notification.openURL = lien;
      notification.setTriggerDate(rappel.date);
      await notification.schedule();
    }
    return rappels[0] || null;
  } catch (erreur) {
    // Un souci de notification ne doit jamais empêcher de noter ses pompes.
    console.error(`Rappels : ${erreur}`);
    return null;
  }
}


// ============================================================
//  7. FENÊTRES (questions et messages)
// ============================================================

async function informer(titre, message) {
  const alerte = new Alert();
  alerte.title = titre;
  alerte.message = message;
  alerte.addCancelAction("OK");
  await alerte.presentAlert();
}

/** Lance une action ; en cas d'erreur, l'explique au lieu de tout arrêter. */
async function sansPlanter(action) {
  try {
    await action();
  } catch (erreur) {
    console.error(String(erreur));
    await informer("Un problème est survenu", String(erreur.message || erreur));
  }
}

/** Pose une question. Renvoie le numéro du bouton, ou -1 si on annule. */
async function demander(titre, message, boutons, annuler = "Annuler") {
  const alerte = new Alert();
  alerte.title = titre;
  alerte.message = message;
  for (const bouton of boutons) alerte.addAction(bouton);
  alerte.addCancelAction(annuler);
  return alerte.presentAlert();
}

/** Demande confirmation avec un bouton rouge. */
async function confirmer(titre, message, bouton) {
  const alerte = new Alert();
  alerte.title = titre;
  alerte.message = message;
  alerte.addDestructiveAction(bouton);
  alerte.addCancelAction("Annuler");
  return (await alerte.presentAlert()) === 0;
}

/** Demande un nombre entier. Renvoie null si on annule. */
async function demanderNombre(titre, message, minimum, valeur = "") {
  let remarque = "";
  while (true) {
    const alerte = new Alert();
    alerte.title = titre;
    alerte.message = remarque + message;
    alerte.addTextField("Nombre de pompes", String(valeur)).setNumberPadKeyboard();
    alerte.addAction("Valider");
    alerte.addCancelAction("Annuler");
    if ((await alerte.presentAlert()) === -1) return null;
    const reponse = alerte.textFieldValue(0).trim();
    const nombre = Number(reponse);
    if (/^\d+$/.test(reponse) && nombre >= minimum && nombre <= MAX_POMPES_PAR_JOUR) {
      return nombre;
    }
    remarque = `Écris un nombre entier entre ${minimum} et ${MAX_POMPES_PAR_JOUR}.\n\n`;
  }
}

/** Fait choisir un jour du défi, jamais dans le futur. null si on annule. */
async function choisirJour(titre) {
  const aujourdhui = numeroDuJour(new Date());
  if (phaseDuDefi(aujourdhui) === "avant") {
    await informer("Pas encore !", `Le défi commence le 1er janvier ${ANNEE}.`);
    return null;
  }
  const dernier = Math.min(aujourdhui, NB_JOURS);
  const choix = [];
  if (dernier === aujourdhui) choix.push([`Aujourd'hui (jour ${dernier})`, dernier]);
  if (aujourdhui > 1 && aujourdhui - 1 <= NB_JOURS) {
    choix.push([`Hier (jour ${aujourdhui - 1})`, aujourdhui - 1]);
  }
  const boutons = choix.map(([texte]) => texte);
  if (dernier > 1) boutons.push("Choisir une date");
  const reponse = await demander(titre, "", boutons);
  if (reponse === -1) return null;
  if (reponse < choix.length) return choix[reponse][1];

  const calendrier = new DatePicker();
  calendrier.minimumDate = dateLocale(1);
  calendrier.maximumDate = dateLocale(dernier);
  calendrier.initialDate = dateLocale(dernier);
  let date;
  try {
    date = await calendrier.pickDate();
  } catch (erreur) {
    return null; // calendrier fermé sans choisir
  }
  const numero = numeroDuJour(date);
  if (numero < 1 || numero > dernier) {
    await informer("Date impossible",
      `Choisis une date entre le 1er janvier et le ${dateEnFrancais(dernier)} ${ANNEE}.`);
    return null;
  }
  return numero;
}

/** Ajoute une ligne à un tableau. action est lancée quand on la touche. */
function ajouterLigne(tableau, titre, sousTitre, action, couleur) {
  const ligne = new UITableRow();
  ligne.height = sousTitre ? 58 : 48;
  const cellule = ligne.addText(titre, sousTitre || undefined);
  cellule.titleFont = Font.mediumSystemFont(16);
  cellule.subtitleFont = Font.systemFont(13);
  cellule.subtitleColor = Color.gray();
  if (couleur) cellule.titleColor = couleur;
  if (action) ligne.onSelect = action; // le tableau se ferme tout seul
  tableau.addRow(ligne);
  return ligne;
}

/**
 * Affiche une liste et attend un choix. Chaque élément : titre, sousTitre,
 * valeur (renvoyée si on touche la ligne), couleur, entete.
 */
async function choisirDansListe(elements) {
  const tableau = new UITable();
  tableau.showSeparators = true;
  let choisi = null;
  for (const element of elements) {
    const action = element.valeur === undefined
      ? null : () => { choisi = element.valeur; };
    const ligne = ajouterLigne(tableau, element.titre, element.sousTitre, action,
      element.couleur);
    ligne.isHeader = Boolean(element.entete);
  }
  await tableau.present();
  return choisi;
}


// ============================================================
//  8. MENU
// ============================================================

// ---- Pompes ----

/**
 * Le menu a pu rester ouvert après minuit : dans ce cas, on demande à quel
 * jour ajouter les pompes. null si on annule.
 */
async function jourPourAjout(jourAffiche) {
  const maintenant = numeroDuJour(new Date());
  if (maintenant === jourAffiche) return jourAffiche;
  const jours = [jourAffiche, maintenant].filter((n) => phaseDuDefi(n) === "pendant");
  const reponse = await demander("Il est passé minuit",
    "À quel jour ajouter ces pompes ?",
    jours.map((n) => `Jour ${n} (${dateEnFrancais(n)})`));
  return reponse === -1 ? null : jours[reponse];
}

async function actionAjouter(stockage, jourAffiche, nombre) {
  const numero = await jourPourAjout(jourAffiche);
  if (numero === null) return;
  await modifier(stockage, (donnees) => ajouterPompes(donnees, numero, nombre));
}

async function actionNombreLibre(stockage, jourAffiche) {
  const nombre = await demanderNombre("Ajouter des pompes", "Combien en as-tu fait ?", 1);
  if (nombre !== null) await actionAjouter(stockage, jourAffiche, nombre);
}

async function actionTerminer(stockage, jourAffiche) {
  const numero = await jourPourAjout(jourAffiche);
  if (numero === null) return;
  const dejaFait = await modifier(stockage, (donnees) => {
    const pompes = pompesDuJour(donnees, numero);
    definirPompes(donnees, numero, Math.max(pompes, numero), "ajout");
    return pompes >= numero;
  });
  if (dejaFait) await informer("Déjà terminé", `L'objectif du jour ${numero} est atteint.`);
}

async function actionAnnuler(stockage) {
  const { donnees } = await charger(stockage);
  const derniere = donnees.operations[donnees.operations.length - 1];
  if (!derniere) {
    await informer("Rien à annuler", "Aucun ajout n'est enregistré.");
    return;
  }
  const numero = numeroDeCle(derniere.jour);
  const quoi = derniere.type === "correction"
    ? "la dernière correction" : `le dernier ajout (+${derniere.apres - derniere.avant})`;
  const accord = await confirmer(`Annuler ${quoi} ?`,
    `Jour ${numero}, ${dateEnFrancais(numero)} : ${derniere.apres} → ${derniere.avant}.`,
    "Oui, annuler");
  if (accord) await modifier(stockage, annulerDerniere);
}

async function actionCorriger(stockage) {
  const numero = await choisirJour("Quel jour corriger ?");
  if (numero === null) return;
  const { donnees } = await charger(stockage);
  const pompes = await demanderNombre(`Jour ${numero}`,
    `${dateEnFrancais(numero)}, objectif ${numero}. Nombre total de pompes ce jour-là :`,
    0, pompesDuJour(donnees, numero));
  if (pompes === null) return;
  await modifier(stockage, (d) => definirPompes(d, numero, pompes, "correction"));
}

// ---- Consulter ----

async function actionSeptJours(stockage) {
  const { donnees } = await charger(stockage);
  const dernier = Math.min(numeroDuJour(new Date()), NB_JOURS);
  const lignes = [{ titre: "Les 7 derniers jours", entete: true }];
  for (let n = dernier; n >= Math.max(1, dernier - 6); n--) {
    const reussi = estReussi(donnees, n);
    lignes.push({
      titre: `${reussi ? "✅" : "▫️"} Jour ${n} : ${pompesDuJour(donnees, n)} / ${n}`,
      sousTitre: dateEnFrancais(n),
      couleur: reussi ? VERT : undefined,
    });
  }
  await choisirDansListe(lignes);
}

// ---- Affichage du menu ----

async function afficherMenu(stockage) {
  let prochainRappel = await mettreAJourRappels(stockage);
  while (true) {
    const infos = await rassemblerInfos(stockage, new Date());
    const { numero, phase, pompes, stats } = infos;
    const lieu = stockage.type === "icloud" ? "iCloud Drive" : "iPhone";
    const lignes = [];

    if (phase === "pendant") {
      const atteint = pompes >= numero;
      lignes.push(
        { titre: `Jour ${numero} : ${pompes} / ${numero}`, entete: true,
          couleur: atteint ? VERT : ORANGE,
          sousTitre: atteint ? "Objectif atteint" : `Encore ${numero - pompes}` },
        { titre: "+5 pompes", valeur: () => actionAjouter(stockage, numero, 5) },
        { titre: "+10 pompes", valeur: () => actionAjouter(stockage, numero, 10) },
        { titre: "+25 pompes", valeur: () => actionAjouter(stockage, numero, 25) },
        { titre: "Nombre libre", valeur: () => actionNombreLibre(stockage, numero) },
        { titre: "Objectif du jour terminé", valeur: () => actionTerminer(stockage, numero) });
    } else if (phase === "avant") {
      lignes.push({ titre: `J-${1 - numero}`, entete: true, couleur: ORANGE,
        sousTitre: `Le défi commence le 1er janvier ${ANNEE}` });
    } else {
      lignes.push({ titre: "Défi terminé", entete: true, couleur: ORANGE,
        sousTitre: `${stats.reussis} / ${NB_JOURS} jours réussis` });
    }

    if (phase !== "avant") {
      lignes.push(
        { titre: "Annuler le dernier ajout", valeur: () => actionAnnuler(stockage) },
        { titre: "Corriger un jour passé", valeur: () => actionCorriger(stockage) },
        { titre: "Voir les 7 derniers jours", valeur: () => actionSeptJours(stockage) });
    }
    if (phase !== "apres") {
      const heures = HEURES_RAPPEL.map((heure) => `${heure} h`).join(", ");
      lignes.push({ titre: `Rappels : ${heures}`,
        sousTitre: prochainRappel
          ? `Prochain : ${dateEnFrancais(numeroDuJour(prochainRappel.date))} à `
            + `${prochainRappel.date.getHours()} h`
          : "Aucun prévu. Vérifie Réglages > Notifications > Scriptable" });
    }
    lignes.push(
      { titre: `Total : ${formaterNombre(stats.total)} / ${formaterNombre(OBJECTIF_ANNUEL)}`,
        sousTitre: `Jours réussis : ${stats.reussis} · stockage : ${lieu}` });

    const action = await choisirDansListe(lignes);
    if (!action) return; // menu fermé
    await sansPlanter(action);
    prochainRappel = await mettreAJourRappels(stockage);

    // On prévient le widget tout de suite, sans attendre la fermeture du menu.
    Script.setWidget(await construireWidget("medium"));

    // Objectif tout juste atteint : on ferme le menu, la journée est faite.
    if (phase === "pendant" && pompes < numero) {
      const { donnees } = await charger(stockage);
      if (estReussi(donnees, numero)) {
        await informer("Bravo !", `Jour ${numero} : objectif de ${pluriel(numero, "pompe")} atteint.`);
        return;
      }
    }
  }
}


// ============================================================
//  9. DÉMARRAGE
// ============================================================

/** Y a-t-il déjà des données à cet endroit ? */
function contientDonnees(type) {
  try {
    const stockage = ouvrirStockage(type);
    return listerDossier(stockage, stockage.dossier)
      .some(({ nom }) => nom === NOM_DONNEES || nom === NOM_SECOURS);
  } catch (erreur) {
    return false;
  }
}

/** Ouvre le stockage choisi ; pose la question au premier lancement. */
async function preparerStockage() {
  const reglages = lireReglages();
  if (reglages) return ouvrirStockage(reglages.stockage);

  const types = ["icloud", "local"];
  const existants = types.map(contientDonnees);
  const noms = ["iCloud Drive", "Sur cet iPhone"]
    .map((nom, i) => (existants[i] ? `${nom} (données trouvées)` : nom));
  const reponse = await demander("Où garder tes données ?",
    "iCloud Drive (conseillé) : tu gardes tout si tu changes d'iPhone.\n\n"
    + "Sur cet iPhone : supprimer Scriptable efface tout.", noms);
  if (reponse === -1) return null;
  const stockage = ouvrirStockage(types[reponse]);
  creerDossier(stockage);
  ecrireReglages({ stockage: stockage.type, dejaUtilise: existants[reponse] });
  return stockage;
}

/** Vérifie les données et répare si besoin. Renvoie false pour s'arrêter. */
async function verifierDonnees(stockage) {
  const lecture = await charger(stockage);

  if (lecture.etat === "secours") {
    mettreDeCoteFichiersAbimes(stockage);
    enregistrer(stockage, lecture.donnees, null);
    await informer("Données réparées", "Le fichier était abîmé ou absent. La copie de "
      + "secours a été remise en place. Vérifie ton dernier ajout.");
  } else if (lecture.etat === "abime") {
    const nombre = Object.keys(lecture.donnees.jours).length;
    const reponse = await demander("Données abîmées",
      `${pluriel(nombre, "jour")} encore lisible${nombre > 1 ? "s" : ""}. Les fichiers `
      + `abîmés seront gardés dans le dossier ${NOM_DOSSIER}.`,
      ["Continuer avec ces jours"], "Ne rien toucher");
    if (reponse === -1) return false;
    mettreDeCoteFichiersAbimes(stockage);
    enregistrer(stockage, lecture.donnees, null);
  } else if (lecture.etat === "introuvable") {
    const accord = await confirmer("Données introuvables",
      `Le fichier ${NOM_DONNEES} a disparu. Si tu viens de changer d'iPhone, attends `
      + "qu'iCloud ait fini puis relance le script.", "Repartir de zéro");
    if (!accord) return false;
    enregistrer(stockage, lecture.donnees, null);
  } else if (lecture.etat === "nouveau") {
    enregistrer(stockage, lecture.donnees, null);
  }

  const reglages = lireReglages();
  if (!reglages || !reglages.dejaUtilise) {
    ecrireReglages({ stockage: stockage.type, dejaUtilise: true });
  }
  return true;
}

async function principal() {
  if (config.runsInWidget) {
    Script.setWidget(await construireWidget(config.widgetFamily));
    Script.complete();
    return;
  }
  if (config.runsWithSiri || args.shortcutParameter) {
    // Lancé par l'app Raccourcis : on redessine en silence, sans menu ni question.
    Script.setWidget(await construireWidget("medium"));
    const reglages = lireReglages();
    if (reglages) {
      try {
        await mettreAJourRappels(ouvrirStockage(reglages.stockage));
      } catch (erreur) {
        console.error(String(erreur));
      }
    }
    Script.complete();
    return;
  }
  await sansPlanter(async () => {
    const stockage = await preparerStockage();
    if (!stockage || !(await verifierDonnees(stockage))) return;
    await afficherMenu(stockage);
    Script.setWidget(await construireWidget("medium"));
  });
  Script.complete();
}

await principal();
