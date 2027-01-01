require("node:events").defaultMaxListeners = 100;
// Imite l'app Scriptable pour pouvoir tester defi365.js sur un ordinateur.
// Les règles suivent la doc officielle (ex. : copy() refuse d'écraser).
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");

const SOURCE = fs.readFileSync(path.join(__dirname, "..", "defi365.js"), "utf8");
const AsyncFunction = (async () => {}).constructor;

/** Un objet qui accepte n'importe quelle propriété ou méthode. */
class Libre {
  constructor() {
    return new Proxy(this, {
      get: (o, cle) => (cle in o || typeof cle === "symbol" || cle === "then"
        ? o[cle] : () => new Libre()),
    });
  }
}

class Appareil {
  constructor() {
    this.racine = fs.mkdtempSync(path.join(os.tmpdir(), "defi365-"));
    process.on("exit", () => fs.rmSync(this.racine, { recursive: true, force: true }));
    for (const d of ["local", "icloud", "biblio"]) fs.mkdirSync(this.chemin(d));
    this.icloudActif = true;
    this.telechargementEchoue = false;
    this.ecritures = 0;
    this.rappels = new Map(); // notifications programmées, par identifiant
    this.affiches = new Map(); // notifications déjà reçues
    this.programmations = 0;
    this.notificationsRefusees = false;
  }

  chemin(...morceaux) { return path.join(this.racine, ...morceaux); }

  donnees(lieu = "local") {
    return JSON.parse(fs.readFileSync(this.chemin(lieu, "Defi365", "defi365.json"), "utf8"));
  }

  gestionnaire(lieu) {
    const app = this;
    if (lieu === "icloud" && !app.icloudActif) throw new Error("iCloud désactivé");
    const interdit = () => { throw new Error("un fichier a été chargé en mémoire"); };
    return {
      documentsDirectory: () => app.chemin(lieu),
      libraryDirectory: () => app.chemin("biblio"),
      joinPath: (a, b) => path.join(a, b),
      fileExists: (p) => fs.existsSync(p),
      createDirectory: (p, tout) => { fs.mkdirSync(p, { recursive: Boolean(tout) }); },
      listContents: (p) => fs.readdirSync(p),
      fileSize: (p) => fs.statSync(p).size / 1000,
      read: interdit,
      readImage: interdit,
      readString: (p) => (/\.json$/.test(p) ? fs.readFileSync(p, "utf8") : interdit()),
      writeString: (p, t) => { app.ecritures++; fs.writeFileSync(p, t); },
      remove: (p) => fs.unlinkSync(p),
      copy: (a, b) => {
        if (fs.existsSync(b)) throw new Error("la destination existe déjà");
        fs.copyFileSync(a, b);
      },
      move: (a, b) => {
        if (fs.existsSync(b)) throw new Error("la destination existe déjà");
        fs.renameSync(a, b);
      },
      downloadFileFromiCloud: async (p) => {
        if (app.telechargementEchoue) throw new Error("hors ligne");
        const fantome = path.join(path.dirname(p), `.${path.basename(p)}.icloud`);
        if (fs.existsSync(fantome)) fs.renameSync(fantome, p);
      },
    };
  }

  /**
   * Lance defi365.js.
   *  quand     date locale "2027-01-12T10:00"
   *  reponses  ce que l'utilisateur touche, dans l'ordre :
   *            "texte d'une ligne ou d'un bouton", null pour fermer,
   *            { bouton, texte } pour un champ, { date } pour le calendrier,
   *            { alors } pour agir entre deux écrans
   */
  async lancer(quand, reponses = [], options = {}) {
    const app = this;
    const journal = { alertes: [], tableaux: [], widget: null, envois: [], imprevus: [] };
    app.journal = journal;
    const suite = [...reponses];
    let maintenant = new Date(quand).getTime();
    const DateFixe = class extends Date {
      constructor(...a) { if (a.length) super(...a); else super(maintenant); }
    };
    const suivante = (ecran) => {
      while (suite.length && suite[0] && suite[0].alors) {
        const r = suite.shift().alors(app);
        if (r) maintenant = new Date(r).getTime();
      }
      if (!suite.length) { journal.imprevus.push(ecran); return null; }
      return suite.shift();
    };

    class Alert {
      constructor() { this.boutons = []; this.champs = []; }
      addAction(t) { this.boutons.push(t); }
      addDestructiveAction(t) { this.boutons.push(t); }
      addCancelAction(t) { this.annuler = t; }
      addTextField(_, valeur = "") {
        this.champs.push(valeur);
        return { setNumberPadKeyboard() {} };
      }
      textFieldValue(i) { return this.champs[i]; }
      async presentAlert() {
        journal.alertes.push(`${this.title} | ${this.message}`);
        if (!this.boutons.length) return -1; // simple message : on touche OK
        const r = suivante(`alerte « ${this.title} »`);
        if (r === null) return -1;
        if (r.texte !== undefined) this.champs[0] = r.texte;
        const bouton = r.bouton || r;
        if (bouton === this.annuler) return -1;
        const i = this.boutons.findIndex((b) => b.startsWith(bouton));
        if (i < 0) { journal.imprevus.push(`bouton « ${bouton} » absent de ${this.boutons}`); return -1; }
        return i;
      }
    }
    class UITableRow {
      addText(titre, sousTitre) { this.titre = titre; this.sousTitre = sousTitre; return {}; }
    }
    class UITable {
      constructor() { this.lignes = []; }
      addRow(l) { this.lignes.push(l); }
      async present() {
        journal.tableaux.push(this.lignes.map((l) => `${l.titre} | ${l.sousTitre || ""}`));
        const r = suivante(`tableau « ${this.lignes[0].titre} »`);
        if (r === null) return;
        const ligne = this.lignes.find((l) => l.onSelect && l.titre.startsWith(r));
        if (!ligne) { journal.imprevus.push(`ligne « ${r} » absente`); return; }
        ligne.onSelect(0);
      }
    }
    class DatePicker {
      async pickDate() {
        journal.calendrier = { min: this.minimumDate, max: this.maximumDate };
        const r = suivante("calendrier");
        if (!r) throw new Error("annulé");
        return new Date(r.date);
      }
    }
    // Widget : on garde l'arbre des éléments pour relire ou dessiner l'écran.
    class Pile {
      constructor() { this.type = "pile"; this.enfants = []; this.sens = "ligne"; }
      ajouter(e) { this.enfants.push(e); return e; }
      addText(texte) {
        return this.ajouter({ type: "texte", texte, centerAlignText() { this.centre = true; } });
      }
      addImage(image) { return this.ajouter({ type: "image", image }); }
      addSpacer(taille) { return this.ajouter({ type: "espace", taille }); }
      addStack() { return this.ajouter(new Pile()); }
      layoutVertically() { this.sens = "colonne"; }
      centerAlignContent() { this.alignement = "center"; }
      bottomAlignContent() { this.alignement = "flex-end"; }
      setPadding(...p) { this.marges = p; }
      textes() {
        return this.enfants.flatMap((e) => (e.type === "pile" ? e.textes()
          : e.type === "texte" ? [e.texte] : e.image && e.image.symbole ? [`[${e.image.symbole}]`] : []));
      }
    }
    class ListWidget extends Pile { constructor() { super(); this.sens = "colonne"; } }
    class Color {
      constructor(hex) { this.hex = hex; }
      static gray() { return new Color("#888888"); }
    }
    class DrawContext {
      constructor() { this.formes = []; }
      addPath(p) { this.forme = p; }
      setFillColor(c) { this.couleur = c; }
      fillPath() { this.formes.push({ ...this.forme, couleur: this.couleur.hex }); }
      getImage() { return { barre: this.formes, size: this.size }; }
    }
    const retirer = (liste) => async (ids) => { ids.forEach((id) => liste.delete(id)); };
    class Notification {
      setTriggerDate(date) { this.nextTriggerDate = date; }
      async schedule() {
        if (app.notificationsRefusees) throw new Error("refusé");
        app.programmations++;
        app.rappels.set(this.identifier, this);
        if (app.rappels.size > 64) throw new Error("plus de 64 rappels");
      }
      static async allPending() { return [...app.rappels.values()]; }
      static async allDelivered() { return [...app.affiches.values()]; }
    }
    Notification.removePending = retirer(app.rappels);
    Notification.removeDelivered = retirer(app.affiches);
    const Font = new Proxy({}, { get: (_, nom) => (taille) => ({ nom, taille }) });

    const faux = {
      config: { runsInWidget: false, runsWithSiri: false, widgetFamily: null, ...options.config },
      args: { shortcutParameter: null, ...options.args },
      FileManager: { local: () => app.gestionnaire("local"), iCloud: () => app.gestionnaire("icloud") },
      Script: { setWidget: (w) => { journal.widget = w; journal.envois.push(w.textes().join(" ")); }, complete: () => { journal.fini = true; } },
      SFSymbol: { named: (nom) => ({ image: { symbole: nom } }) },
      Path: class { addRoundedRect(rect) { this.rect = rect; } },
      Rect: class { constructor(x, y, width, height) { Object.assign(this, { x, y, width, height }); } },
      Size: class { constructor(width, height) { Object.assign(this, { width, height }); } },
      LinearGradient: Libre,
      console: { log() {}, warn() {}, error() {} },
      Date: DateFixe,
      Alert, UITable, UITableRow, DatePicker, ListWidget, Color, DrawContext, Font, Notification,
      URLScheme: { forRunningScript: () => "scriptable:///run/defi365" },
    };
    let code = SOURCE;
    if (options.exporter) {
      code = SOURCE.replace(/\nawait principal\(\);\s*$/, `\nreturn { ${options.exporter} };`);
      if (code === SOURCE) throw new Error("dernière ligne de defi365.js introuvable");
    }
    const resultat = await new AsyncFunction(...Object.keys(faux), code)(...Object.values(faux));
    if (options.exporter) return resultat;
    journal.reste = suite;
    return journal;
  }

  async widget(quand, famille) {
    return (await this.lancer(quand, [], { config: { runsInWidget: true, widgetFamily: famille } })).widget;
  }
}

module.exports = { Appareil };
