"""Monte toutes les vidéos du Défi 365 en un seul film vertical.

Utilisation simple : double-cliquer sur montage.bat, ou glisser le dossier
Defi365 dessus. En ligne de commande :

    python montage.py "C:\\chemin\\vers\\Defi365" --duree 1

Le script lit les vidéos et defi365.json sans jamais les modifier. Il ne
demande que Python et ffmpeg, aucun autre module.
"""
import argparse
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ANNEE = 2027
NB_JOURS = 365
LARGEUR, HAUTEUR, IMAGES_PAR_SECONDE = 1080, 1920, 30
SON_HZ = 48000
EXTENSIONS = {".mov", ".mp4", ".m4v", ".3gp", ".avi", ".mkv", ".webm"}
MOTIF_VIDEO = re.compile(r"^(2027-\d\d-\d\d)_jour-(\d{3})(\.\w+)$", re.IGNORECASE)
ORANGE, VERT, BLANC, GRIS = "0xFF9F0A", "0x30D158", "0xFFFFFF", "0x98989F"

# Polices grasses de Windows, puis de Linux et Mac (pour les tests).
POLICES = [
    r"C:\Windows\Fonts\segoeuib.ttf",
    r"C:\Windows\Fonts\arialbd.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
]


class Probleme(Exception):
    """Erreur expliquée simplement à l'utilisateur."""


# ------------------------------------------------------------
#  Lecture du dossier et des données
# ------------------------------------------------------------

def cle_du_jour(numero):
    """1 donne "2027-01-01"."""
    return str(datetime.date(ANNEE, 1, 1) + datetime.timedelta(days=numero - 1))


def nombre(valeur):
    """66795 donne "66 795"."""
    return f"{valeur:,}".replace(",", " ")


def pluriel(valeur, mot):
    return f"{nombre(valeur)} {mot}{'s' if valeur > 1 else ''}"


def dossiers_possibles():
    """Endroits où le dossier Defi365 se trouve d'habitude."""
    ici = Path(__file__).resolve().parent
    maison = Path.home()
    return [
        ici / "Defi365",
        maison / "iCloudDrive" / "iCloud~dk~simonbs~Scriptable" / "Defi365",
        maison / "iCloudDrive" / "Scriptable" / "Defi365",
        maison / "iCloudDrive" / "Defi365",
        maison / "Videos" / "Defi365",
        maison / "Downloads" / "Defi365",
        maison / "Desktop" / "Defi365",
    ]


def trouver_dossier(choisi):
    if choisi:
        dossier = Path(choisi.strip('"')).expanduser().resolve()
        if not dossier.is_dir():
            raise Probleme(f"Ce dossier n'existe pas : {dossier}")
        # On accepte aussi que l'on donne directement le dossier "videos".
        if dossier.name.lower() == "videos" and (dossier.parent / "defi365.json").exists():
            return dossier.parent
        return dossier
    for dossier in dossiers_possibles():
        if (dossier / "defi365.json").exists():
            return dossier
    raise Probleme("Dossier Defi365 introuvable. Fais glisser le dossier Defi365 "
                   "sur montage.bat.")


def lire_donnees(dossier, fichier=None):
    """Lit defi365.json, ou la copie de secours s'il est abîmé."""
    chemins = ([Path(fichier)] if fichier
               else [dossier / "defi365.json", dossier / "defi365.secours.json"])
    for chemin in chemins:
        try:
            donnees = json.loads(chemin.read_text(encoding="utf-8-sig"))
            if isinstance(donnees, dict) and isinstance(donnees.get("jours"), dict):
                if chemin.name == "defi365.secours.json":
                    print("Attention : defi365.json illisible, copie de secours utilisée.")
                return donnees
        except (OSError, ValueError):
            pass
    raise Probleme(f"Impossible de lire {chemins[0]}. Ce fichier donne le total de "
                   "pompes : copie-le avec le dossier videos.")


def pompes_du_jour(donnees, numero):
    fiche = donnees["jours"].get(cle_du_jour(numero))
    pompes = fiche.get("pompes") if isinstance(fiche, dict) else None
    return pompes if type(pompes) is int and pompes > 0 else 0


def bilan(donnees):
    """Total réel de pompes et nombre de jours où l'objectif est atteint."""
    pompes = {n: pompes_du_jour(donnees, n) for n in range(1, NB_JOURS + 1)}
    return sum(pompes.values()), sum(pompes[n] >= n for n in pompes)


def trouver_videos(dossier, donnees):
    """Liste triée de (numéro du jour, chemin). Une seule vidéo par jour."""
    source = dossier / "videos"
    if not source.is_dir():
        source = dossier
    par_jour = {}
    for chemin in sorted(source.iterdir()):
        morceaux = MOTIF_VIDEO.match(chemin.name)
        if not morceaux or not chemin.is_file():
            continue
        cle, numero, extension = morceaux[1], int(morceaux[2]), morceaux[3].lower()
        if extension not in EXTENSIONS:
            continue
        if not 1 <= numero <= NB_JOURS or cle_du_jour(numero) != cle:
            print(f"Ignoré, date et jour ne vont pas ensemble : {chemin.name}")
            continue
        par_jour.setdefault(numero, []).append(chemin)

    videos = []
    for numero, chemins in sorted(par_jour.items()):
        if len(chemins) > 1:
            # Vidéo remplacée puis recopiée : on garde celle notée dans le JSON.
            fiche = donnees["jours"].get(cle_du_jour(numero))
            video = fiche.get("video") if isinstance(fiche, dict) else None
            note = video.get("fichier") if isinstance(video, dict) else None
            chemins.sort(key=lambda c: (c.name == note, c.stat().st_mtime))
            print(f"Jour {numero} : plusieurs vidéos, j'utilise {chemins[-1].name}")
        videos.append((numero, chemins[-1]))
    return videos


# ------------------------------------------------------------
#  ffmpeg
# ------------------------------------------------------------

def trouver_outil(nom):
    """Cherche ffmpeg à côté du script, puis dans Windows."""
    ici = Path(__file__).resolve().parent
    for chemin in (ici / f"{nom}.exe", ici / "ffmpeg" / "bin" / f"{nom}.exe"):
        if chemin.exists():
            return str(chemin)
    trouve = shutil.which(nom)
    if not trouve:
        raise Probleme(f"{nom} n'est pas installé. Ouvre l'invite de commandes et tape :\n"
                       "    winget install Gyan.FFmpeg\n"
                       "puis ferme cette fenêtre et recommence.")
    return trouve


def lancer(commande, dossier=None):
    """Lance ffmpeg ou ffprobe et renvoie ce qu'il affiche."""
    resultat = subprocess.run(
        [str(c) for c in commande], cwd=dossier, stdin=subprocess.DEVNULL,
        capture_output=True, encoding="utf-8", errors="replace")
    if resultat.returncode:
        lignes = resultat.stderr.strip().splitlines()
        raise RuntimeError(lignes[-1] if lignes else "erreur inconnue")
    return resultat.stdout


class Atelier:
    """Fabrique les extraits dans un dossier temporaire, loin des originaux."""

    def __init__(self, dossier, duree, position, avec_son):
        self.dossier = Path(dossier)
        self.ffmpeg = trouver_outil("ffmpeg")
        self.ffprobe = trouver_outil("ffprobe")
        self.images = max(1, round(duree * IMAGES_PAR_SECONDE))
        self.duree = self.images / IMAGES_PAR_SECONDE  # durée exacte en images
        self.position = position
        self.avec_son = avec_son
        filtres = lancer([self.ffmpeg, "-hide_banner", "-filters"])
        if " drawtext " not in filtres:
            raise Probleme("Ce ffmpeg ne sait pas écrire de texte. Installe la version "
                           "complète : winget install Gyan.FFmpeg")
        self.sait_convertir_hdr = " zscale " in filtres and " tonemap " in filtres
        # Police et textes sont lus dans ce dossier : aucun souci avec les
        # accents, les espaces ou le "C:" des chemins Windows.
        police = next((p for p in POLICES if os.path.exists(p)), None)
        if not police:
            raise Probleme("Aucune police trouvée (Segoe UI ou Arial).")
        shutil.copyfile(police, self.dossier / "police.ttf")

    def texte(self, nom, contenu, taille, couleur, y, contour=True):
        """Filtre ffmpeg qui écrit un texte centré."""
        (self.dossier / f"{nom}.txt").write_text(contenu, encoding="utf-8", newline="")
        filtre = (f"drawtext=fontfile=police.ttf:textfile={nom}.txt:expansion=none:"
                  f"fontsize={taille}:fontcolor={couleur}:x=(w-text_w)/2:y={y}")
        if contour:
            filtre += ":borderw=5:bordercolor=black@0.75"
        return filtre

    def sortie(self, nom, images):
        """Réglages identiques pour chaque extrait, pour pouvoir les coller."""
        return ["-map", "[v]", "-map", "[a]", "-frames:v", images,
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-bf", "0",
                "-pix_fmt", "yuv420p", "-color_primaries", "bt709", "-color_trc", "bt709",
                "-colorspace", "bt709", "-video_track_timescale", "30000",
                "-c:a", "pcm_s16le", "-ar", SON_HZ, "-ac", "2",
                "-map_metadata", "-1", "-y", nom]

    def analyser(self, video):
        infos = json.loads(lancer([
            self.ffprobe, "-v", "error", "-show_streams", "-show_format", "-of", "json", video]))
        images = [f for f in infos["streams"] if f.get("codec_type") == "video"
                  and not f.get("disposition", {}).get("attached_pic")]
        if not images:
            raise RuntimeError("aucune image dans ce fichier")
        # Les iPhone récents ajoutent une piste "son spatial" que ffmpeg ne lit pas.
        sons = [f for f in infos["streams"] if f.get("codec_type") == "audio"
                and f.get("codec_name") not in (None, "none", "unknown", "apac")]
        duree = float(images[0].get("duration") or infos["format"].get("duration") or 0)
        hdr = images[0].get("color_transfer") in ("arib-std-b67", "smpte2084")
        return images[0]["index"], sons[0]["index"] if sons else None, duree, hdr

    def extrait(self, video, texte, nom):
        """Un extrait de la vidéo d'un jour, avec son texte."""
        piste_image, piste_son, duree_video, hdr = self.analyser(video)
        libre = max(0.0, duree_video - self.duree)
        debut = {"debut": 0.0, "milieu": libre / 2, "fin": libre}[self.position]
        if not self.avec_son:
            piste_son = None
        try:
            self._encoder(video, texte, nom, debut, piste_image, piste_son, hdr)
        except RuntimeError:
            if piste_son is None:
                raise
            # Son illisible : on garde au moins l'image.
            self._encoder(video, texte, nom, debut, piste_image, None, hdr)

    def _encoder(self, video, texte, nom, debut, piste_image, piste_son, hdr):
        d = f"{self.duree:.6f}"
        couleurs = ""
        # Les iPhone filment souvent en HDR : sans conversion, l'image est terne.
        if hdr and self.sait_convertir_hdr:
            couleurs = ("zscale=t=linear:npl=203,format=gbrpf32le,zscale=p=bt709,"
                        "tonemap=mobius:param=0.6:desat=0,zscale=t=bt709:m=bt709:r=tv,")
        # La vidéo entière au centre ; derrière, la même agrandie et floue
        # remplit l'écran quand elle a été filmée en largeur.
        image = (
            f"[0:{piste_image}]setpts=PTS-STARTPTS,fps={IMAGES_PAR_SECONDE},"
            f"tpad=stop_mode=clone:stop_duration={d},trim=duration={d},"
            f"{couleurs}format=yuv420p,split[a1][a2];"
            f"[a1]scale=270:480:force_original_aspect_ratio=increase,crop=270:480,"
            f"boxblur=12:2,eq=brightness=-0.12,scale={LARGEUR}:{HAUTEUR},setsar=1[fond];"
            f"[a2]scale={LARGEUR}:{HAUTEUR}:force_original_aspect_ratio=decrease:"
            f"force_divisible_by=2,setsar=1[net];"
            f"[fond][net]overlay=(W-w)/2:(H-h)/2,"
            f"{self.texte('jour', texte, 76, BLANC, 'h-text_h-260')},format=yuv420p[v]")
        entrees = ["-ss", f"{debut:.3f}", "-i", video]
        if piste_son is None:
            entrees += ["-f", "lavfi", "-i", f"anullsrc=r={SON_HZ}:cl=stereo"]
            son = f"[1:a]atrim=duration={d}[a]"
        else:
            fondu = min(0.03, self.duree / 4)  # évite un "clac" entre deux jours
            son = (f"[0:{piste_son}]aresample={SON_HZ}:async=1:first_pts=0,"
                   f"aformat=sample_fmts=s16:channel_layouts=stereo,apad,atrim=duration={d},"
                   f"afade=t=in:d={fondu},afade=t=out:st={self.duree - fondu:.6f}:d={fondu}[a]")
        lancer([self.ffmpeg, "-hide_banner", "-v", "error", *entrees,
                "-filter_complex", f"{image};{son}", *self.sortie(nom, self.images)], self.dossier)

    def ecran_fin(self, total, reussis, nb_videos, nom, duree=4):
        parfait = reussis == NB_JOURS
        textes = [
            self.texte("fin1", "DÉFI 365", 110, ORANGE, 520, False),
            self.texte("fin2", nombre(total), 200, BLANC, 760, False),
            self.texte("fin3", "pompes" if total > 1 else "pompe", 80, GRIS, 990, False),
            self.texte("fin4", f"{pluriel(reussis, 'jour')} {'réussis' if reussis > 1 else 'réussi'}"
                       f" sur {NB_JOURS}", 62, VERT if parfait else BLANC, 1190, False),
            self.texte("fin5", pluriel(nb_videos, "vidéo"), 56, GRIS, 1320, False),
        ]
        fond = f"color=c=0x121214:s={LARGEUR}x{HAUTEUR}:r={IMAGES_PAR_SECONDE}:d={duree}"
        filtre = (f"[0:v]{','.join(textes)},fade=t=in:d=0.4,setsar=1,format=yuv420p[v];"
                  f"[1:a]atrim=duration={duree}[a]")
        lancer([self.ffmpeg, "-hide_banner", "-v", "error", "-f", "lavfi", "-i", fond,
                "-f", "lavfi", "-i", f"anullsrc=r={SON_HZ}:cl=stereo",
                "-filter_complex", filtre,
                *self.sortie(nom, duree * IMAGES_PAR_SECONDE)], self.dossier)

    def assembler(self, extraits, nom):
        """Colle les extraits sans refaire l'image, et compresse le son."""
        liste = self.dossier / "liste.txt"
        liste.write_text("".join(f"file '{e}'\n" for e in extraits), encoding="utf-8")
        lancer([self.ffmpeg, "-hide_banner", "-v", "error", "-f", "concat", "-safe", "0",
                "-i", "liste.txt", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k",
                "-movflags", "+faststart", "-y", nom], self.dossier)
        return self.dossier / nom


# ------------------------------------------------------------
#  Programme principal
# ------------------------------------------------------------

def nom_libre(chemin):
    """Ne remplace jamais un fichier : montage.mp4, montage_2.mp4..."""
    chemin = Path(chemin).expanduser().resolve()
    if chemin.suffix.lower() != ".mp4":
        chemin = chemin.with_name(chemin.name + ".mp4")
    essai, numero = chemin, 2
    while essai.exists():
        essai = chemin.with_name(f"{chemin.stem}_{numero}{chemin.suffix}")
        numero += 1
    return essai


def duree_valide(texte):
    valeur = float(texte.replace(",", "."))
    if not 0.1 <= valeur <= 60:
        raise argparse.ArgumentTypeError("la durée doit être entre 0,1 et 60 secondes")
    return valeur


def lire_options(arguments):
    p = argparse.ArgumentParser(description="Monte les vidéos du Défi 365 en un film vertical.")
    p.add_argument("dossier", nargs="?", help="dossier Defi365 (cherché tout seul sinon)")
    p.add_argument("--json", help="autre emplacement de defi365.json")
    p.add_argument("--sortie", help="film à créer (montage_defi365.mp4 à côté du script)")
    p.add_argument("--duree", type=duree_valide, default=1.0,
                   help="secondes gardées par jour (1 par défaut)")
    p.add_argument("--position", choices=["debut", "milieu", "fin"], default="milieu",
                   help="partie gardée de chaque vidéo (milieu par défaut)")
    p.add_argument("--pompes-reelles", action="store_true",
                   help="affiche les pompes vraiment faites, pas l'objectif du jour")
    p.add_argument("--sans-son", action="store_true", help="film muet")
    return p.parse_args(arguments)


def monter(options):
    dossier = trouver_dossier(options.dossier)
    print(f"Dossier : {dossier}")
    donnees = lire_donnees(dossier, options.json)
    videos = trouver_videos(dossier, donnees)
    if not videos:
        raise Probleme(f"Aucune vidéo nommée comme 2027-01-01_jour-001.mov dans {dossier}.")
    total, reussis = bilan(donnees)
    print(f"{pluriel(len(videos), 'vidéo')}, {pluriel(total, 'pompe')}, "
          f"{pluriel(reussis, 'jour')} avec l'objectif atteint.")

    sortie = nom_libre(options.sortie
                       or Path(__file__).resolve().parent / "montage_defi365.mp4")
    if not sortie.parent.is_dir():
        raise Probleme(f"Ce dossier n'existe pas : {sortie.parent}")

    with tempfile.TemporaryDirectory(prefix="defi365_") as temporaire:
        atelier = Atelier(temporaire, options.duree, options.position, not options.sans_son)
        extraits, ratees = [], []
        for rang, (numero, chemin) in enumerate(videos, 1):
            print(f"[{rang}/{len(videos)}] Jour {numero}", flush=True)
            pompes = pompes_du_jour(donnees, numero) if options.pompes_reelles else numero
            nom = f"jour_{numero:03}.mov"
            try:
                atelier.extrait(chemin, f"Jour {numero} - {pluriel(pompes, 'pompe')}", nom)
                extraits.append(nom)
            except RuntimeError as erreur:
                print(f"    Vidéo illisible, ignorée : {chemin.name} ({erreur})")
                ratees.append(chemin.name)
        if not extraits:
            raise Probleme("Aucune vidéo n'a pu être lue.")
        print("Écran de fin et assemblage...", flush=True)
        atelier.ecran_fin(total, reussis, len(extraits), "fin.mov")
        film = atelier.assembler([*extraits, "fin.mov"], "film.mp4")
        # Le film n'apparaît à sa place qu'une fois complet.
        shutil.move(film, sortie)

    if ratees:
        print(f"\n{len(ratees)} vidéo(s) ignorée(s) : {', '.join(ratees)}")
    print(f"\nTerminé ! Ton film : {sortie}")
    return sortie


def principal(arguments=None):
    for flux in (sys.stdout, sys.stderr):
        if hasattr(flux, "reconfigure"):
            flux.reconfigure(encoding="utf-8", errors="replace")
    try:
        monter(lire_options(arguments))
        return 0
    except Probleme as erreur:
        print(f"\n{erreur}")
    except RuntimeError as erreur:
        print(f"\nffmpeg a échoué : {erreur}")
    except OSError as erreur:
        print(f"\nFichier inaccessible ou disque plein : {erreur}")
    except KeyboardInterrupt:
        print("\nArrêté. Aucun film n'a été créé.")
    return 1


if __name__ == "__main__":
    sys.exit(principal())
