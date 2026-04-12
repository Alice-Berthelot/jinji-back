# Jinji - Back-end

Bienvenue dans le back-end de **Jinji**, l'application web de gestion des congés payés et absences pour les Transports Teyssier.

---

## Technologies utilisées

- **Framework :** Django 6
- **API REST :** Django Rest Framework 3.16
- **Base de données :** PostgreSQL
- **Éditeur de code :** VSCode
- **Versioning :** GitHub

---

## Liens utiles

- **Front-end (Next.js + Tailwind) :** [Lien vers le repo front](https://github.com/Alice-Berthelot/jinji-front)

---

## Objectifs du projet

Le back-end gère :

- La gestion des utilisateurs et rôles (collaborateurs, managers, RH, direction)
- Les congés payés annuels selon le Code du travail français
- L’API REST pour communiquer avec le front-end

Ce projet vise à permettre :

- Un suivi précis des congés
- Une administration globale via Django Admin
- Une base solide pour des extensions futures (autres types d’absences, forfait-jours, etc.)

---

## Installation et lancement

1. Cloner le repo :

   ```bash
   git clone https://github.com/tonrepo/jinji-back.git

   ```

2. Créer un environnement virtuel :

python -m venv env
source env/bin/activate # Mac/Linux
env\Scripts\activate # Windows

3. Installer les dépendances :

pip install -r requirements.txt

4. Configurer la base de données PostgreSQL (mettre les infos dans .env)

5. Lancer les migrations :

python manage.py migrate
(penser à faire python manage.py makemigrations en cas de modification des models)

6. Lancer le serveur de développement :

python manage.py runserver
