// Variables used by Scriptable.
// These must be at the very top of the file. Do not edit.
// always-run-in-app: true; icon-color: orange;
// icon-glyph: dumbbell; share-sheet-inputs: file-url;

// ============================================================
//  DÉFI 365 : 1 pompe le 1er janvier 2027, 365 le 31 décembre.
//
//  Ce fichier fait tout :
//   - sur l'écran d'accueil ou verrouillé, il dessine le widget ;
//   - quand tu touches le widget, il ouvre le menu ;
//   - depuis le menu Partager, il range la vidéo reçue.
//
//  Plan : 1. Réglages   2. Dates      3. Calculs   4. Sauvegarde
//         5. Vidéos     6. Widget     7. Fenêtres  8. Menu
//         9. Démarrage
// ============================================================


// ============================================================
//  1. RÉGLAGES
// ============================================================

const ANNEE = 2027;
const NB_JOURS = 365;
const OBJECTIF_ANNUEL = 66795; // 1 + 2 + 3 + ... + 365
const PALIERS = [50, 100, 200, 300, 365];
const MAX_POMPES_PAR_JOUR = 10000; // évite les fautes de frappe
const MAX_ANNULATIONS = 200; // nombre d'actions que l'on peut annuler

const NOM_DOSSIER = "Defi365";
const NOM_DONNEES = "defi365.json";
const NOM_SECOURS = "defi365.secours.json"; // copie de la version précédente
const NOM_REGLAGES = "defi365-reglages.json"; // retient : local ou iCloud

const EXTENSIONS_VIDEO = ["mov", "mp4", "m4v", "3gp", "avi", "mkv", "webm"];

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

/** Quand redessiner le widget : dans 30 min, ou juste après minuit. */
function prochainRafraichissement(maintenant) {
  const apresMinuit = new Date(maintenant.getFullYear(), maintenant.getMonth(),
    maintenant.getDate() + 1, 0, 0, 30);
  const bientot = new Date(maintenant.getTime() + 30 * 60 * 1000);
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

/** Taille lisible à partir de kilo-octets. */
function formaterTaille(ko) {
  if (ko < 1000) return `${Math.round(ko)} Ko`;
  if (ko < 1000000) return `${(ko / 1000).toFixed(1).replace(".", ",")} Mo`;
  return `${(ko / 1000000).toFixed(2).replace(".", ",")} Go`;
}


// ============================================================
//  4. SAUVEGARDE
//  Dossier Defi365 :
//    defi365.json           les données
//    defi365.secours.json   la version précédente
//    videos/                les vidéos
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
    const dossier = fm.joinPath(fm.documentsDirectory(), NOM_DOSSIER);
    return { type, fm, dossier, dossierVideos: fm.joinPath(dossier, "videos") };
  } catch (erreur) {
    throw new Error("iCloud Drive n'est pas disponible. Active-le dans Réglages > "
      + "ton nom > iCloud, et autorise Scriptable.");
  }
}

function creerDossiers(stockage) {
  if (!stockage.fm.fileExists(stockage.dossierVideos)) {
    stockage.fm.createDirectory(stockage.dossierVideos, true);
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
  creerDossiers(stockage);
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
//  5. VIDÉOS
//  C'est le contenu du dossier "videos" qui fait foi. Les fichiers
//  sont copiés par iOS : ils ne passent jamais par la mémoire du script.
// ============================================================

/** "2027-01-01_jour-001" */
function nomDeBase(numero) {
  return `${cleDuJour(numero)}_jour-${String(numero).padStart(3, "0")}`;
}

/** Vidéos rangées par numéro de jour : Map(numéro -> liste de fichiers). */
function listerVideos(stockage) {
  const videos = new Map();
  for (const fichier of listerDossier(stockage, stockage.dossierVideos)) {
    const morceaux = /^(.+_jour-(\d{3}))\.([a-z0-9]+)$/i.exec(fichier.nom);
    if (!morceaux) continue;
    const numero = Number(morceaux[2]);
    if (phaseDuDefi(numero) !== "pendant" || nomDeBase(numero) !== morceaux[1]) continue;
    if (!EXTENSIONS_VIDEO.includes(morceaux[3].toLowerCase())) continue;
    videos.set(numero, [...(videos.get(numero) || []), fichier]);
  }
  return videos;
}

/** Jours passés (et aujourd'hui) qui n'ont pas de vidéo. */
function joursSansVideo(videos, aujourdhui) {
  const manquants = [];
  for (let n = 1; n <= Math.min(aujourdhui, NB_JOURS); n++) {
    if (!videos.has(n)) manquants.push(n);
  }
  return manquants;
}

/** Espace occupé par toutes les vidéos, en kilo-octets. */
function espaceUtilise(stockage, donnees, videos) {
  let total = 0;
  for (const [numero, fichiers] of videos) {
    for (const fichier of fichiers) {
      if (fichier.fantome) {
        // Vidéo restée dans iCloud : on reprend la taille notée à l'ajout.
        const fiche = donnees.jours[cleDuJour(numero)];
        total += (fiche && fiche.video && fiche.video.tailleKo) || 0;
      } else {
        total += stockage.fm.fileSize(
          stockage.fm.joinPath(stockage.dossierVideos, fichier.nom)) || 0;
      }
    }
  }
  return total;
}

/** iOS donne parfois "file:///mon%20fichier.mov" : on en fait un chemin. */
function cheminDepuisUrl(url) {
  if (!url.startsWith("file://")) return url;
  const chemin = url.slice("file://".length);
  try {
    return decodeURIComponent(chemin);
  } catch (erreur) {
    return chemin;
  }
}

function extensionVideo(chemin) {
  const morceaux = /\.([a-z0-9]+)$/i.exec(chemin);
  if (!morceaux || !EXTENSIONS_VIDEO.includes(morceaux[1].toLowerCase())) {
    throw new Error("Ce fichier n'est pas une vidéo reconnue ("
      + EXTENSIONS_VIDEO.join(", ") + ").");
  }
  return morceaux[1];
}

/**
 * Copie une vidéo dans le dossier du défi. L'ancienne vidéo du jour n'est
 * supprimée qu'une fois la nouvelle copiée en entier et vérifiée.
 */
async function rangerVideo(stockage, source, numero) {
  creerDossiers(stockage);
  const fm = stockage.fm;
  const chemin = (nom) => fm.joinPath(stockage.dossierVideos, nom);
  const extension = extensionVideo(source);
  const base = nomDeBase(numero);
  const provisoire = chemin(`${base}_en-cours.${extension}`);
  const cible = chemin(`${base}.${extension}`);

  // Enlève les restes d'une copie interrompue.
  for (const { nom } of listerDossier(stockage, stockage.dossierVideos)) {
    if (nom.includes("_en-cours.")) fm.remove(chemin(nom));
  }

  const anciennes = listerVideos(stockage).get(numero) || [];
  for (const ancienne of anciennes) {
    if (ancienne.fantome) await fm.downloadFileFromiCloud(chemin(ancienne.nom));
  }

  const misesDeCote = [];
  try {
    fm.copy(source, provisoire);
    if (!fm.fileExists(provisoire) || !fm.fileSize(provisoire)
        || Math.abs(fm.fileSize(provisoire) - fm.fileSize(source)) > 1) {
      throw new Error("la copie est incomplète");
    }
    for (const { nom } of anciennes) {
      const deCote = nom.replace(/\.([^.]+)$/, "_ancienne.$1");
      fm.move(chemin(nom), chemin(deCote));
      misesDeCote.push([nom, deCote]);
    }
    fm.move(provisoire, cible);
  } catch (erreur) {
    // On remet tout comme avant.
    for (const [nom, deCote] of misesDeCote) fm.move(chemin(deCote), chemin(nom));
    if (fm.fileExists(provisoire)) fm.remove(provisoire);
    throw new Error("La vidéo n'a pas pu être copiée, rien n'a été remplacé. "
      + `Vérifie la place libre sur l'iPhone. (${erreur.message || erreur})`);
  }
  for (const [, deCote] of misesDeCote) fm.remove(chemin(deCote));

  const tailleKo = Math.round(fm.fileSize(cible));
  await modifier(stockage, (donnees) => {
    ficheDuJour(donnees, numero).video = {
      fichier: `${base}.${extension}`, tailleKo, ajouteeLe: new Date().toISOString(),
    };
  });
  return tailleKo;
}

/** Si un remplacement a été coupé au milieu, remet l'ancienne vidéo en place. */
function reparerVideos(stockage) {
  const fm = stockage.fm;
  const videos = listerVideos(stockage);
  for (const { nom } of listerDossier(stockage, stockage.dossierVideos)) {
    const morceaux = /^.+_jour-(\d{3})_ancienne\.[a-z0-9]+$/i.exec(nom);
    if (!morceaux) continue;
    const chemin = fm.joinPath(stockage.dossierVideos, nom);
    if (videos.has(Number(morceaux[1]))) fm.remove(chemin);
    else fm.move(chemin, fm.joinPath(stockage.dossierVideos, nom.replace("_ancienne", "")));
  }
}

/**
 * Copie les données et les vidéos dans un dossier choisi (clé USB, iCloud
 * Drive...). Les vidéos déjà copiées sont sautées.
 */
async function copierVersDossier(stockage, dossierChoisi) {
  const fm = stockage.fm;
  const sansPrive = (chemin) => chemin.replace(/^\/private/, "").replace(/\/+$/, "");
  // Si on choisit directement une copie existante, on la met à jour.
  const destination = sansPrive(dossierChoisi).endsWith(`/${NOM_DOSSIER}`)
    ? dossierChoisi : fm.joinPath(dossierChoisi, NOM_DOSSIER);
  if (sansPrive(destination) === sansPrive(stockage.dossier)) {
    throw new Error("C'est déjà le dossier du défi. Choisis un autre dossier.");
  }
  const destinationVideos = fm.joinPath(destination, "videos");
  if (!fm.fileExists(destinationVideos)) fm.createDirectory(destinationVideos, true);

  const { texte } = await charger(stockage);
  fm.writeString(fm.joinPath(destination, NOM_DONNEES), texte);

  let copiees = 0;
  for (const fichiers of listerVideos(stockage).values()) {
    for (const { nom } of fichiers) {
      const source = fm.joinPath(stockage.dossierVideos, nom);
      const cible = fm.joinPath(destinationVideos, nom);
      if (stockage.type === "icloud") await fm.downloadFileFromiCloud(source);
      if (fm.fileExists(cible)) {
        if (fm.fileSize(cible) === fm.fileSize(source)) continue;
        fm.remove(cible); // ancienne copie : l'original reste dans le défi
      }
      fm.copy(source, cible);
      copiees++;
    }
  }
  return copiees;
}


// ============================================================
//  6. WIDGET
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
  const { numero, pompes, videos } = infos;
  const atteint = pompes >= numero;
  const couleur = atteint ? VERT : ORANGE;
  const aVideo = videos.has(numero);

  const haut = pile.addStack();
  haut.centerAlignContent();
  ecrire(haut, `JOUR ${numero}`, Font.boldSystemFont(13), couleur);
  haut.addSpacer();
  dessinerSymbole(haut, aVideo ? "video.fill" : "video.slash", 20, aVideo ? VERT : GRIS);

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
  const { numero, stats, videos } = infos;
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
  droite.addSpacer(4);
  dessinerLigne(droite, "Vidéos", `${videos.size} / ${numero}`, BLANC);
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
    videos: listerVideos(stockage),
  };
}

/** Fabrique le widget. Ne modifie jamais les données. */
async function construireWidget(famille) {
  const maintenant = new Date();
  const widget = new ListWidget();
  const circulaire = String(famille).startsWith("accessory");
  widget.refreshAfterDate = prochainRafraichissement(maintenant);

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
      pluriel(infos.videos.size, "vidéo"),
    ], infos.stats.reussis === NB_JOURS ? VERT : ORANGE);
  } else if (famille === "small") {
    dessinerPetit(widget, infos);
  } else {
    dessinerMoyen(widget, infos);
  }
  return widget;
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
  await informer(dejaFait ? "Déjà terminé" : "Bravo !",
    `Jour ${numero} : objectif de ${pluriel(numero, "pompe")} atteint.`);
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

// ---- Vidéos ----

/**
 * Ajoute ou remplace une vidéo.
 * source : fichier reçu par le menu Partager, sinon null (on ouvre Fichiers).
 * jour : déjà connu, sinon null (on le demande).
 */
async function actionAjouterVideo(stockage, source = null, jour = null) {
  if (source) extensionVideo(source); // refuse tout de suite une photo
  const numero = jour === null ? await choisirJour("Vidéo de quel jour ?") : jour;
  if (numero === null) return;

  if (listerVideos(stockage).has(numero)) {
    const accord = await confirmer("Remplacer la vidéo ?",
      `Le jour ${numero} (${dateEnFrancais(numero)}) a déjà une vidéo. `
      + "L'ancienne sera supprimée du défi.", "Remplacer");
    if (!accord) return;
  }

  let fichier = source;
  if (!fichier) {
    try {
      [fichier] = await DocumentPicker.open(["public.movie"]);
    } catch (erreur) {
      console.log(`Aucun fichier choisi : ${erreur}`);
    }
    if (!fichier) return;
    fichier = cheminDepuisUrl(fichier);
  }

  const taille = await rangerVideo(stockage, fichier, numero);
  const { donnees } = await charger(stockage);
  const total = espaceUtilise(stockage, donnees, listerVideos(stockage));
  await informer("Vidéo ajoutée",
    `Jour ${numero}, ${dateEnFrancais(numero)} (${formaterTaille(taille)}).\n`
    + `Espace total utilisé : ${formaterTaille(total)}.`);
}

async function actionVoirVideo(stockage) {
  const videos = listerVideos(stockage);
  if (!videos.size) {
    await informer("Aucune vidéo", "Tu n'as pas encore ajouté de vidéo.");
    return;
  }
  const jours = [...videos.keys()].sort((a, b) => b - a);
  const numero = await choisirDansListe([
    { titre: "Voir la vidéo d'un jour", entete: true },
    ...jours.map((n) => ({ titre: `Jour ${n}`, sousTitre: dateEnFrancais(n), valeur: n })),
  ]);
  if (numero === null) return;

  const chemin = stockage.fm.joinPath(stockage.dossierVideos, videos.get(numero)[0].nom);
  if (stockage.type === "icloud") await stockage.fm.downloadFileFromiCloud(chemin);
  const lecteur = await demander(`Jour ${numero}`, dateEnFrancais(numero),
    ["Lire la vidéo", "Autre lecteur (si l'écran reste vide)"]);
  if (lecteur === 0) await QuickLook.present(chemin, true);
  if (lecteur === 1) await WebView.loadFile(chemin, undefined, true);
}

async function actionJoursSansVideo(stockage) {
  const aujourdhui = numeroDuJour(new Date());
  const manquants = joursSansVideo(listerVideos(stockage), aujourdhui);
  if (!manquants.length) {
    await informer("Tout est là", "Aucune vidéo ne manque.");
    return;
  }
  const numero = await choisirDansListe([
    { titre: pluriel(manquants.length, "jour") + " sans vidéo",
      sousTitre: "Touche un jour pour ajouter sa vidéo", entete: true },
    ...manquants.reverse().map((n) => ({
      titre: n === aujourdhui ? `Jour ${n} (aujourd'hui)` : `Jour ${n}`,
      sousTitre: dateEnFrancais(n), valeur: n,
    })),
  ]);
  if (numero !== null) await actionAjouterVideo(stockage, null, numero);
}

async function actionSeptJours(stockage) {
  const { donnees } = await charger(stockage);
  const videos = listerVideos(stockage);
  const dernier = Math.min(numeroDuJour(new Date()), NB_JOURS);
  const lignes = [{ titre: "Les 7 derniers jours", entete: true }];
  for (let n = dernier; n >= Math.max(1, dernier - 6); n--) {
    const reussi = estReussi(donnees, n);
    lignes.push({
      titre: `${reussi ? "✅" : "▫️"} Jour ${n} : ${pompesDuJour(donnees, n)} / ${n}`,
      sousTitre: `${dateEnFrancais(n)} · ${videos.has(n) ? "vidéo ajoutée" : "pas de vidéo"}`,
      couleur: reussi ? VERT : undefined,
    });
  }
  await choisirDansListe(lignes);
}

async function actionCopierVersDossier(stockage) {
  let dossier = null;
  try {
    dossier = await DocumentPicker.openFolder();
  } catch (erreur) {
    console.log(`Aucun dossier choisi : ${erreur}`);
  }
  if (!dossier) return;
  const copiees = await copierVersDossier(stockage, cheminDepuisUrl(dossier));
  await informer("Copie terminée",
    `Nouvelles vidéos copiées : ${copiees}.\nTout est dans le dossier ${NOM_DOSSIER}.`);
}

// ---- Affichage du menu ----

async function afficherMenu(stockage) {
  while (true) {
    const infos = await rassemblerInfos(stockage, new Date());
    const { numero, phase, pompes, stats, videos, donnees } = infos;
    const espace = formaterTaille(espaceUtilise(stockage, donnees, videos));
    const lieu = stockage.type === "icloud" ? "iCloud Drive" : "iPhone";
    const lignes = [];

    if (phase === "pendant") {
      const atteint = pompes >= numero;
      lignes.push(
        { titre: `Jour ${numero} : ${pompes} / ${numero}`, entete: true,
          couleur: atteint ? VERT : ORANGE,
          sousTitre: `${atteint ? "Objectif atteint" : `Encore ${numero - pompes}`} · `
            + (videos.has(numero) ? "vidéo ajoutée" : "vidéo manquante") },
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
        { titre: "Ajouter ou remplacer une vidéo", sousTitre: "Depuis l'app Fichiers",
          valeur: () => actionAjouterVideo(stockage) },
        { titre: "Voir la vidéo d'un jour", valeur: () => actionVoirVideo(stockage) },
        { titre: "Jours sans vidéo",
          sousTitre: pluriel(joursSansVideo(videos, numero).length, "jour"),
          valeur: () => actionJoursSansVideo(stockage) },
        { titre: "Voir les 7 derniers jours", valeur: () => actionSeptJours(stockage) });
    }
    lignes.push(
      { titre: "Copier vers un dossier pour le PC", sousTitre: "Vidéos et données",
        valeur: () => actionCopierVersDossier(stockage) },
      { titre: `Total : ${formaterNombre(stats.total)} / ${formaterNombre(OBJECTIF_ANNUEL)}`,
        sousTitre: `${pluriel(videos.size, "vidéo")} · ${espace} · stockage : ${lieu}` });

    const action = await choisirDansListe(lignes);
    if (!action) return; // menu fermé
    await sansPlanter(action);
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
  const reponse = await demander("Où ranger tes vidéos ?",
    "iCloud Drive : tes vidéos arrivent toutes seules sur ton PC, mais l'offre "
    + "gratuite est limitée à 5 Go.\n\nSur cet iPhone : pas de limite iCloud, mais "
    + "supprimer Scriptable efface tout. Pense à copier souvent vers le PC.", noms);
  if (reponse === -1) return null;
  const stockage = ouvrirStockage(types[reponse]);
  creerDossiers(stockage);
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
  reparerVideos(stockage);
  return true;
}

/** Fichiers reçus du menu Partager ou de l'app Raccourcis. */
function fichiersRecus() {
  const recus = [...(args.fileURLs || [])];
  if (!recus.length && args.shortcutParameter) {
    recus.push(...[args.shortcutParameter].flat().filter(
      (x) => typeof x === "string" && /^(file:\/\/)?\//.test(x)));
  }
  return recus.map(cheminDepuisUrl);
}

async function principal() {
  if (config.runsInWidget) {
    Script.setWidget(await construireWidget(config.widgetFamily));
    Script.complete();
    return;
  }
  await sansPlanter(async () => {
    const stockage = await preparerStockage();
    if (!stockage || !(await verifierDonnees(stockage))) return;
    const recus = fichiersRecus();
    if (recus.length) {
      for (const fichier of recus) {
        await sansPlanter(() => actionAjouterVideo(stockage, fichier));
      }
    } else if (config.runsInActionExtension) {
      await informer("Aucune vidéo reçue", "Dans Photos, choisis Partager > Enregistrer "
        + "dans Fichiers. Puis touche le widget et « Ajouter ou remplacer une vidéo ».");
    } else {
      await afficherMenu(stockage);
    }
    Script.setWidget(await construireWidget("medium"));
  });
  Script.complete();
}

await principal();
