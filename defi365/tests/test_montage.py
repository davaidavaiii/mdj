"""Teste montage.py avec de fausses vidéos. Lancer avec :

    python defi365/tests/test_montage.py
"""
import contextlib
import hashlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import montage  # noqa: E402


def ffmpeg(*arguments):
    subprocess.run(["ffmpeg", "-v", "error", "-y", *map(str, arguments)], check=True)


def fausse_video(chemin, couleur="red", taille="360x640", duree=3, son=True, options=()):
    """Vidéo unie : sa couleur permet de vérifier l'ordre du montage."""
    piste_son = ["-f", "lavfi", "-i", f"sine=440:d={duree}", "-c:a", "aac"] if son else []
    ffmpeg("-f", "lavfi", "-i", f"color={couleur}:s={taille}:d={duree}:r=30", *piste_son,
           *(options or ["-pix_fmt", "yuv420p"]), chemin)


def sonder(film):
    texte = subprocess.run(
        ["ffprobe", "-v", "error", "-count_frames", "-show_streams", "-of", "json", film],
        check=True, capture_output=True, text=True).stdout
    flux = json.loads(texte)["streams"]
    return next(f for f in flux if f["codec_type"] == "video"), \
        next(f for f in flux if f["codec_type"] == "audio")


def couleur_a(film, seconde, x=540, y=960):
    """Couleur (R, V, B) d'un point du film."""
    return tuple(subprocess.run(
        ["ffmpeg", "-v", "error", "-ss", str(seconde), "-i", film, "-frames:v", "1",
         "-vf", f"crop=2:2:{x}:{y},format=rgb24", "-f", "rawvideo", "-"],
        check=True, capture_output=True).stdout[:3])


def dominante(rvb):
    return "RVB"[max(range(3), key=lambda i: rvb[i])]


def volume(film, debut, duree):
    texte = subprocess.run(
        ["ffmpeg", "-ss", str(debut), "-t", str(duree), "-i", film, "-vn", "-af",
         "volumedetect", "-f", "null", "-"], capture_output=True, text=True).stderr
    return float(texte.split("max_volume:")[1].split("dB")[0])


class TestMontage(unittest.TestCase):
    def setUp(self):
        temporaire = tempfile.TemporaryDirectory()
        self.addCleanup(temporaire.cleanup)
        # Espace, accent et apostrophe : pièges classiques des dossiers Windows.
        self.racine = Path(temporaire.name) / "Vidéos d'été"
        self.dossier = self.racine / "Defi365"
        self.videos = self.dossier / "videos"
        self.videos.mkdir(parents=True)
        self.film = self.racine / "film.mp4"

    def ecrire(self, pompes, **autres):
        jours = {montage.cle_du_jour(n): {"pompes": p} for n, p in pompes.items()}
        for n, video in autres.get("videos", {}).items():
            jours[montage.cle_du_jour(n)]["video"] = {"fichier": video}
        (self.dossier / "defi365.json").write_text(
            json.dumps({"version": 1, "jours": jours}), encoding="utf-8")

    def nom(self, n, extension="mov"):
        return self.videos / f"{montage.cle_du_jour(n)}_jour-{n:03}.{extension}"

    def lancer(self, *options):
        affichage = io.StringIO()
        with contextlib.redirect_stdout(affichage):
            code = montage.principal([str(self.dossier), "--sortie", str(self.film), *options])
        return code, affichage.getvalue()

    def empreintes(self):
        return {f.name: (hashlib.sha256(f.read_bytes()).hexdigest(), f.stat().st_mtime_ns)
                for f in self.dossier.rglob("*") if f.is_file()}

    def test_bilan_identique_au_widget(self):
        self.assertEqual(montage.cle_du_jour(1), "2027-01-01")
        self.assertEqual(montage.cle_du_jour(365), "2027-12-31")
        parfait = {"jours": {montage.cle_du_jour(n): {"pompes": n} for n in range(1, 366)}}
        self.assertEqual(montage.bilan(parfait), (66795, 365))
        etrange = {"jours": {"2027-01-01": {"pompes": 5}, "2027-01-02": {"pompes": 1},
                             "2027-01-03": None, "2027-01-04": {"pompes": "9"},
                             "2028-01-01": {"pompes": 99}}}
        self.assertEqual(montage.bilan(etrange), (6, 1))

    def test_montage_complet(self):
        # Jours 1, 2, 10, 100 dans l'ordre, malgré des vidéos très différentes.
        fausse_video(self.nom(100, "mp4"), "blue", taille="640x360")           # en largeur
        fausse_video(self.nom(1), "red")
        fausse_video(self.nom(2, "MOV"), "lime", duree=0.4, son=False)         # courte, muette
        fausse_video(self.nom(10), "red", taille="640x360",                    # HDR iPhone
                     options=["-vf", "zscale=t=linear:p=bt709:m=gbr:tin=bt709:pin=bt709:"
                              "min=bt709,format=gbrpf32le,zscale=p=bt2020:t=arib-std-b67:"
                              "m=bt2020nc:r=tv:npl=203,format=yuv420p10le", "-c:v", "libx265", "-x265-params", "log-level=none",
                              "-pix_fmt", "yuv420p10le", "-color_primaries", "bt2020",
                              "-color_trc", "arib-std-b67", "-colorspace", "bt2020nc"])
        self.nom(5).write_bytes(b"ceci n'est pas une video")                   # abîmée
        fausse_video(self.videos / "2027-01-03_jour-007.mov")                  # incohérente
        fausse_video(self.videos / "vacances.mov")
        self.ecrire({1: 1, 2: 5, 3: 3, 10: 4, 100: 100})
        avant = self.empreintes()

        code, texte = self.lancer()
        self.assertEqual(code, 0, texte)
        self.assertEqual(self.empreintes(), avant, "les originaux ne changent pas")
        self.assertIn("113 pompes, 4 jours", texte)
        self.assertIn("2027-01-05_jour-005.mov", texte)
        self.assertIn("2027-01-03_jour-007.mov", texte)

        image, son = sonder(self.film)
        self.assertEqual((image["width"], image["height"]), (1080, 1920))
        self.assertEqual((image["codec_name"], image["pix_fmt"]), ("h264", "yuv420p"))
        self.assertEqual(int(image["nb_read_frames"]), 4 * 30 + 4 * 30)
        self.assertAlmostEqual(float(image["duration"]), 8, delta=0.01)
        self.assertAlmostEqual(float(son["duration"]), 8, delta=0.05)
        ordre = "".join(dominante(couleur_a(self.film, s)) for s in (0.5, 1.5, 2.5, 3.5))
        self.assertEqual(ordre, "RVRB")
        # HDR : le rouge (255 à l'origine) reste vif, ni sombre ni délavé.
        rouge, vert, _ = couleur_a(self.film, 2.5)
        self.assertGreater(rouge, 210)
        self.assertLess(vert, 40)
        # Vidéo en largeur : le haut est rempli par le fond flou, pas noir.
        self.assertGreater(couleur_a(self.film, 3.5, y=100)[2], 100)
        # Le son est gardé, sauf pour la vidéo muette et l'écran de fin.
        self.assertGreater(volume(self.film, 0.2, 0.6), -30)
        self.assertLess(volume(self.film, 1.2, 0.6), -60)
        self.assertLess(volume(self.film, 5, 2), -60)

    def test_duree_reglable_et_film_existant(self):
        fausse_video(self.nom(1), "red")
        fausse_video(self.nom(2), "lime")
        self.ecrire({1: 1})
        self.film.write_bytes(b"ancien film")
        code, texte = self.lancer("--duree", "0,5", "--position", "fin", "--sans-son",
                                  "--pompes-reelles")
        self.assertEqual(code, 0, texte)
        self.assertEqual(self.film.read_bytes(), b"ancien film")
        image, _ = sonder(self.racine / "film_2.mp4")
        self.assertEqual(int(image["nb_read_frames"]), 2 * 15 + 120)

    def test_video_filmee_telephone_tourne(self):
        droite = self.racine / "droite.mp4"
        fausse_video(droite, "red", taille="640x360")
        ffmpeg("-display_rotation", "90", "-i", droite, "-c", "copy", self.nom(1))
        self.ecrire({1: 1})
        code, texte = self.lancer()
        self.assertEqual(code, 0, texte)
        # Une fois redressée elle remplit l'écran : rouge franc jusqu'en haut.
        self.assertGreater(couleur_a(self.film, 0.5, y=40)[0], 240)

    def test_son_et_image_restent_ensemble(self):
        # 60 jours à la suite : aucun décalage ne doit s'accumuler.
        fausse_video(self.nom(1), "red", taille="90x160", duree=1.2)
        contenu = self.nom(1).read_bytes()
        for n in range(2, 61):
            self.nom(n).write_bytes(contenu)
        self.ecrire({n: n for n in range(1, 61)})
        code, texte = self.lancer()
        self.assertEqual(code, 0, texte)
        image, son = sonder(self.film)
        self.assertEqual(int(image["nb_read_frames"]), 64 * 30)
        self.assertAlmostEqual(float(image["duration"]), 64, delta=0.01)
        self.assertAlmostEqual(float(son["duration"]), 64, delta=0.05)

    def test_deux_videos_pour_un_jour(self):
        fausse_video(self.nom(1, "mp4"), "blue")
        fausse_video(self.nom(1, "mov"), "red")
        self.ecrire({1: 1}, videos={1: self.nom(1, "mp4").name})
        donnees = montage.lire_donnees(self.dossier)
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(montage.trouver_videos(self.dossier, donnees),
                             [(1, self.nom(1, "mp4"))])

    def test_donnees_abimees(self):
        fausse_video(self.nom(1))
        code, texte = self.lancer()
        self.assertEqual(code, 1)
        self.assertIn("Impossible de lire", texte)
        self.ecrire({1: 1})
        (self.dossier / "defi365.json").rename(self.dossier / "defi365.secours.json")
        (self.dossier / "defi365.json").write_text('{"jours": {', encoding="utf-8")
        code, texte = self.lancer()
        self.assertEqual(code, 0, texte)
        self.assertIn("copie de secours utilisée", texte)

    def test_aucune_video(self):
        self.ecrire({1: 1})
        code, texte = self.lancer()
        self.assertEqual(code, 1)
        self.assertIn("Aucune vidéo", texte)
        self.assertFalse(self.film.exists())


if __name__ == "__main__":
    unittest.main()
