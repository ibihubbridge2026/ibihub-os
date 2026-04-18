# Faturox — ibihub Bridge OS

Application **Django 5** pour la gestion interne de **documents commerciaux** (factures, bons de commande, conventions), **partenaires**, **configuration société** et export **PDF** (WeasyPrint).

## Documentation

Tout le détail (fonctionnalités, structure, installation) se trouve dans le dossier **`docs/`** :

- [docs/FONCTIONNALITES.md](docs/FONCTIONNALITES.md) — point des fonctionnalités  
- [docs/projet_structure.md](docs/projet_structure.md) — structure du projet  
- [docs/Etape_demarrage.md](docs/Etape_demarrage.md) — démarrage pas à pas  
- [docs/README.md](docs/README.md) — index de la doc  

## Démarrage rapide

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Compte **staff** requis pour l’interface Bridge (le superuser l’est par défaut).

## Exigences

- Python 3.10+ (3.12 utilisé en local)  
- Dépendances système pour **WeasyPrint** : voir [docs/Etape_demarrage.md](docs/Etape_demarrage.md)  

## Licence / origine

Le dépôt reprend une base de type « django-invoice » ; l’app métier actuelle vit sous `apps/` et les templates **ibihub**.
