# Structure du projet

Racine du dépôt : **Faturox** (projet Django `django_invoice`).

```
Faturox/
├── manage.py
├── requirements.txt
├── db.sqlite3                 # base locale (générée après migrate)
├── django_invoice/            # projet Django
│   ├── settings.py
│   ├── urls.py                # routes racine + admin + apps
│   └── wsgi.py
├── apps/
│   ├── core/                  # transversal
│   │   ├── mixins.py          # StaffRequiredMixin
│   │   └── context_processors.py  # company_config
│   ├── partners/              # partenaires
│   │   ├── models.py          # Partner, PartnerInteraction
│   │   ├── views.py
│   │   ├── forms.py
│   │   ├── urls.py            # namespace: partners
│   │   └── admin.py
│   └── documents/             # documents + PDF + builder
│       ├── models.py          # CompanyConfig, Document, LineItem
│       ├── views.py
│       ├── forms.py
│       ├── urls.py            # namespace: documents
│       ├── admin.py
│       ├── templatetags/
│       └── services/
│           ├── totals.py
│           ├── preview.py
│           └── pdf.py
├── templates/
│   ├── ibihub/                # UI Bridge (base, dashboard, listes, settings, login)
│   └── documents/
│       ├── builders/          # document_builder.html
│       └── pdf/               # gabarits WeasyPrint
├── static/
│   └── branding/              # logos, etc.
├── media/                     # uploads (logo société, etc.) — DEBUG
├── fact_app/                  # héritage django-invoice (non inclus dans INSTALLED_APPS / urls actuelles)
└── docs/                      # cette documentation
```

## Routage principal (`django_invoice/urls.py`)

| Préfixe | Application | Namespace |
|---------|-------------|-----------|
| `/admin/` | Django admin | `admin` |
| `` (racine) | `apps.documents.urls` | `documents` |
| `partners/` | `apps.partners.urls` | `partners` |

## Points d’entrée URL métier (rappel)

- `documents:home` → redirection login / dashboard  
- `documents:login`, `documents:logout`  
- `documents:dashboard`, `documents:document-create-hub`, `documents:document-list`  
- `documents:document-new`, `documents:document-edit`, `documents:document-archive`  
- `documents:document-preview`, `documents:document-save`  
- `documents:pdf`, `documents:document-html`  
- `documents:company-settings`  
- `partners:list`, `partners:create`, `partners:edit`  

## Dépendances clés

- **Django** 5.0.x  
- **WeasyPrint** : PDF HTML/CSS  
- **python-dotenv** : variables d’environnement  
- **Pillow** : champs `ImageField`  
- **gunicorn** : déploiement (optionnel en local)
