# Étapes de démarrage

Environnement testé : **Python 3.12** (3.10+ recommandé pour Django 5).

## 1. Cloner et se placer dans le projet

```bash
cd /chemin/vers/Faturox
```

## 2. Environnement virtuel

```bash
python3 -m venv venv
source venv/bin/activate   # Linux / macOS
# ou : venv\Scripts\activate   sous Windows
```

## 3. Installer les dépendances Python

```bash
pip install -r requirements.txt
```

## 4. WeasyPrint (système)

WeasyPrint s’appuie sur **Pango**, **cairo**, etc. Sous Debian/Ubuntu, en cas d’erreur à l’import ou à la génération PDF :

```bash
sudo apt install libpango-1.0-0 libpangocairo-1.0-0 libgdk-pixbuf2.0-0 libffi-dev shared-mime-info
```

(Adapter selon la distribution.)

## 5. Variables d’environnement (optionnel)

Créer un fichier `.env` à la racine du projet, par exemple :

```env
DJANGO_SECRET_KEY=votre-cle-secrete-longue-et-aleatoire
DJANGO_DEBUG=true
DJANGO_ALLOWED_HOSTS=127.0.0.1,localhost
```

Sans `.env`, les valeurs par défaut du `settings.py` conviennent au **développement local uniquement**.

## 6. Migrations et superutilisateur

```bash
python manage.py migrate
python manage.py createsuperuser
```

Le compte doit avoir **`is_staff`** (coché par défaut pour un superuser) pour accéder aux écrans Bridge (dashboard, documents, partenaires).

## 7. Lancer le serveur de développement

```bash
python manage.py runserver
```

Ouvrir **http://127.0.0.1:8000/** : redirection vers la connexion ou le dashboard.

## 8. Données minimales

- Créer au moins un **partenaire** (`/partners/new/`) avant de créer des documents.
- La **configuration société** est créée automatiquement à la demande (`CompanyConfig.get_solo()`).

## 9. Collecte des fichiers statiques (production)

Avec `DEBUG=False` et un serveur type Gunicorn + WhiteNoise ou nginx :

```bash
python manage.py collectstatic
```

Configurer `STATIC_ROOT` et la livraison des fichiers statiques selon votre hébergeur (non détaillé ici).

---

Pour le détail des écrans et règles métier, voir [FONCTIONNALITES.md](FONCTIONNALITES.md) et [projet_structure.md](projet_structure.md).
