# Défi 365 : installer le widget

## 1. Mettre le script sur l'iPhone

1. Installe **Scriptable** (gratuit) depuis l'App Store, puis ouvre-le une fois.
2. Sur l'iPhone, ouvre `defi365.js` et copie **tout** son contenu.
3. Dans Scriptable, touche **+** en haut à droite et colle.
4. Touche le nom en haut, écris `defi365`, puis **Done**.
5. Touche `defi365` dans la liste et choisis où garder tes données (iCloud Drive est conseillé).

Tu avais déjà installé une première version ? Remplace simplement tout le texte du script par le nouveau. Tes pompes sont conservées.

## 2. Poser le widget

**Écran d'accueil**

1. Reste appuyé sur un endroit vide, puis touche **Modifier** (ou **+**) > **Ajouter un widget**.
2. Cherche **Scriptable** et choisis la petite ou la moyenne taille.
3. Reste appuyé sur le widget > **Modifier le widget**, puis règle :
   - **Script** : `defi365`
   - **When Interacting** : **Run Script**
   - **Parameter** : laisse vide

**Écran verrouillé**

1. Reste appuyé sur l'écran verrouillé > **Personnaliser** > **Écran verrouillé**.
2. Touche la zone sous l'heure, choisis **Scriptable**, puis le rond.
3. Touche le rond et fais les mêmes réglages.

## 3. Passer au jour suivant à minuit

Sans ce réglage, iOS change de jour quand il veut, parfois bien après minuit. À faire une seule fois :

1. Ouvre l'app **Raccourcis** > onglet **Automatisation** > **+**.
2. Choisis **Heure de la journée**, règle **00:00**, répétition **tous les jours**.
3. Coche **Exécuter immédiatement**, puis **Suivant**.
4. Touche **Créer un raccourci**, cherche **Scriptable** et prends l'action **Run Script**.
5. Choisis le script `defi365`. Déplie l'action avec la petite flèche, puis :
   - **Input Type** : laisse **None**
   - **Allow Long Running** : désactivé
   - **Afficher lors de l'exécution** : désactivé
   - **Ouvrir à l'exécution** : désactivé
6. Touche **▶** pour tester, puis la coche bleue pour enregistrer.

L'heure est celle de l'iPhone : réglé sur la France, c'est minuit heure française, été comme hiver.

**Si le widget est encore en retard le lendemain**, ajoute dans la même automatisation l'action Scriptable **Refresh All Widgets**. Elle est plus directe, mais elle ouvre Scriptable à l'écran.

## 4. L'utiliser

Touche le widget et note tes pompes. Il passe au vert quand l'objectif du jour est atteint.

Une fois l'objectif atteint, le menu se ferme tout seul. iOS décide seul du moment où il redessine un widget : après un ajout ou après minuit, le changement peut prendre un quart d'heure, parfois plus. Le menu, lui, est toujours à jour.

## 5. Les rappels

Chaque jour à **8 h, 12 h, 16 h et 20 h**, une notification indique les pompes qu'il reste. Dès que l'objectif est atteint, ceux du reste de la journée sont annulés. Toucher un rappel ouvre le menu.

- Au premier lancement, **autorise les notifications** de Scriptable.
- Les rappels sont prévus 14 jours à l'avance, et prolongés à chaque ouverture du menu.
- Un mode Concentration (Sommeil, par exemple) peut les rendre silencieux. Pour les laisser passer : Réglages > Concentration > ton mode > Apps > ajoute Scriptable.

## En cas de souci

| Problème | Solution |
|---|---|
| Toucher le widget ouvre Scriptable, pas le menu | **When Interacting** doit être sur **Run Script** |
| Le widget ne montre pas le défi | Modifier le widget > **Script** : `defi365` |
| Le widget garde un ancien chiffre | Supprime-le de l'écran et repose-le : il se redessine tout de suite. Tes pompes ne sont pas effacées |
| Aucun rappel | Réglages > Notifications > Scriptable > autorise-les, puis relance le script |
| « Données réparées » | Le fichier était abîmé. Vérifie juste ton dernier ajout |
