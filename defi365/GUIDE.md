# Défi 365 : guide pas à pas

| Fichier | Sert à |
|---|---|
| `defi365.js` | le widget et le menu, sur l'iPhone |
| `montage.bat` et `montage.py` | fabriquer le film, sur le PC |

**Avant de commencer, pense à la place.** Filmer toutes tes pompes ferait plus de 100 Go sur l'année. Le film ne garde qu'une seconde par jour : **filme 5 à 10 secondes**, soit environ 2 à 4 Go en tout. L'offre iCloud gratuite s'arrête à 5 Go, photos et sauvegardes comprises.

## 1. Installer le widget sur l'iPhone

1. Installe **Scriptable** (gratuit) depuis l'App Store, puis ouvre-le une fois.
2. Sur l'iPhone, ouvre `defi365.js` et copie **tout** son contenu.
3. Dans Scriptable, touche **+** en haut à droite et colle.
4. Touche le nom en haut, écris `defi365`, puis **Done**.
5. Touche `defi365` dans la liste. Le script demande où ranger les vidéos :
   - **iCloud Drive** : les vidéos arrivent toutes seules sur le PC. C'est le plus simple si tu as la place.
   - **Sur cet iPhone** : pas de limite iCloud, mais il faut les copier toi-même vers le PC. Supprimer Scriptable efface tout.

Pour changer d'avis plus tard, voir « En cas de souci ».

## 2. Poser le widget

**Écran d'accueil**

1. Reste appuyé sur un endroit vide, puis touche **Modifier** (ou **+**) > **Ajouter un widget**.
2. Cherche **Scriptable** et choisis la petite ou la moyenne taille.
3. Reste appuyé sur le widget > **Modifier le widget**, puis règle :
   - **Script** : `defi365`
   - **When Interacting** : **Run Script** (c'est ce réglage qui ouvre le menu quand tu touches le widget)
   - **Parameter** : laisse vide

**Écran verrouillé**

1. Reste appuyé sur l'écran verrouillé > **Personnaliser** > **Écran verrouillé**.
2. Touche la zone sous l'heure, choisis **Scriptable**, puis le rond.
3. Touche le rond et fais les mêmes réglages.

iOS décide seul du moment où il redessine un widget. Après un ajout ou après minuit, le changement peut prendre quelques minutes. Le menu, lui, est toujours à jour.

## 3. Activer le menu Partager

1. Dans Scriptable, ouvre les réglages du script : touche **⋯** sur `defi365`, puis l'icône de réglages.
2. **Share Sheet Inputs** : coche **File URLs**.
3. Active **Always Run in App**. Sans cela, iOS peut couper le script avec une grosse vidéo.

Pour ajouter une vidéo : **Photos** > ta vidéo > **Partager** > **Scriptable** (ou **Run Script**) > `defi365` > choisis le jour.

### Si Scriptable n'apparaît pas pour une vidéo

La doc de Scriptable ne dit pas si Photos lui transmet les vidéos. **Fais un essai dès le premier jour.** Si cela ne marche pas, passe par Fichiers :

1. Photos > ta vidéo > **Partager** > **Enregistrer dans Fichiers**.
2. Touche le widget > **Ajouter ou remplacer une vidéo** > choisis le jour, puis le fichier.
3. Supprime ensuite la copie faite à l'étape 1 : le défi a la sienne.

## 4. Envoyer les vidéos vers le PC

Il te faut le dossier **Defi365** complet : `defi365.json` et le dossier `videos`.

**Si tu as choisi iCloud Drive**

1. Sur le PC, installe **iCloud pour Windows** (Microsoft Store), connecte-toi et active **iCloud Drive**.
2. Dans l'Explorateur, ouvre **iCloud Drive**, puis le dossier de Scriptable (il peut s'appeler `iCloud~dk~simonbs~Scriptable`).
3. Clic droit sur **Defi365** > **Toujours conserver sur cet appareil**, et attends la fin du téléchargement.

Sans rien installer, tu peux aussi passer par icloud.com > Drive > Scriptable.

**Si tu as choisi « Sur cet iPhone »**

1. Branche une clé USB compatible avec l'iPhone.
2. Touche le widget > **Copier vers un dossier pour le PC** > choisis la clé.
3. Branche la clé sur le PC. La fois suivante, seules les nouvelles vidéos sont copiées.

Fais-le au moins une fois par semaine : c'est ta seule sauvegarde.

## 5. Faire le film sur le PC

**Une seule fois**, ouvre le menu Démarrer, tape `cmd`, puis Entrée, et lance :

```
winget install Python.Python.3.13
winget install Gyan.FFmpeg
```

Ferme ensuite la fenêtre noire. Mets `montage.bat` et `montage.py` ensemble dans un dossier.

**À chaque film**, fais glisser le dossier **Defi365** sur `montage.bat`. Le film `montage_defi365.mp4` apparaît à côté. Tes vidéos ne sont jamais modifiées, et un ancien film n'est jamais écrasé.

**Options**, dans une fenêtre `cmd` ouverte dans ce dossier :

| Exemple | Effet |
|---|---|
| `montage.bat Defi365 --duree 1.5` | 1,5 seconde par jour |
| `montage.bat Defi365 --position fin` | garde la fin des vidéos (`debut`, `milieu` ou `fin` ; `milieu` par défaut) |
| `montage.bat Defi365 --pompes-reelles` | affiche les pompes vraiment faites, pas l'objectif du jour |
| `montage.bat Defi365 --sans-son` | film muet |

## En cas de souci

| Problème | Solution |
|---|---|
| Toucher le widget ouvre Scriptable, pas le menu | **When Interacting** doit être sur **Run Script** |
| Le widget affiche « Select script » | Modifier le widget > **Script** : `defi365` |
| « Données réparées » | Le fichier était abîmé. Vérifie juste ton dernier ajout |
| La vidéo reste noire dans le menu | Choisis **Autre lecteur**, ou ouvre-la dans Fichiers (stockage iCloud) |
| « Vidéo illisible » pendant le film | Elle est sautée. Vérifie qu'elle est bien téléchargée sur le PC |
| Changer de stockage | Copie d'abord tout avec **Copier vers un dossier pour le PC**, puis demande de l'aide : ce n'est pas automatique |

## Pour les curieux : lancer les tests

```
node --test defi365/tests/test_defi365.js
python defi365/tests/test_montage.py
```
