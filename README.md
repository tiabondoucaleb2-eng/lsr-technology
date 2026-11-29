# LSR TECHNOLOGY

Prototype de plateforme scolaire pour le Lycée Scientifique Régional de Fada N'Gourma.
Devise : **DISCIPLINE • TRAVAIL • EXCELLENCE**

## Fonctionnalités de cette première version
- Site public et actualités
- Connexion par rôle : administration, enseignant, élève et parent
- Tableau de bord
- Publication d'actualités (administrateurs et enseignants)
- Publication de travaux/devoirs (administrateurs et enseignants)
- Création de comptes par l'administration
- Base de données SQLite locale

## Installation (Windows)
1. Installer Python 3.10 ou plus récent.
2. Décompresser le dossier.
3. Ouvrir un terminal dans le dossier `LSR_TECHNOLOGY`.
4. Exécuter :
   ```bash
   py -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   ```
5. Créer le premier compte administrateur :
   ```bash
   flask --app app create-admin
   ```
6. Lancer l'application :
   ```bash
   flask --app app run
   ```
7. Ouvrir `http://127.0.0.1:5000` dans le navigateur.

## Avant toute utilisation réelle
Ceci est un prototype de démonstration, pas encore un système officiel prêt à accueillir les données des élèves.
- Obtenir l'autorisation de la direction avant de publier le nom, le logo, les photos ou les informations officielles du lycée.
- Ne pas saisir de vraies notes, coordonnées, mots de passe ou données personnelles dans cette version de démonstration.
- Pour une mise en ligne : définir une clé secrète forte dans `LSR_SECRET_KEY`, désactiver le mode debug, activer HTTPS, ajouter une protection CSRF, des sauvegardes, une politique de confidentialité et faire auditer la sécurité.
- Les comptes des parents doivent être créés et associés aux élèves par l'administration dans une prochaine version.
- Les notes, emplois du temps et dossiers individuels ne sont pas encore implémentés.

## Structure
- `app.py` : routes, authentification et base de données
- `templates/` : pages HTML
- `static/css/style.css` : design
- `static/js/main.js` : interactions
