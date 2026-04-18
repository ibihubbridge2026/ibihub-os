# Point des fonctionnalités — ibihub Bridge OS (Faturox)

Application Django 5 orientée **hub interne** pour créer, prévisualiser, enregistrer et exporter des **documents commerciaux** (factures, bons de commande, conventions) avec identité **ibihub Bridge**.

## Accès et sécurité

- **Authentification** : connexion (`/login/`), déconnexion (`/logout/`), redirection vers le tableau de bord pour les utilisateurs déjà connectés.
- **Plateforme métier** : les vues principales (dashboard, documents, partenaires, réglages société) sont protégées par **`StaffRequiredMixin`** : compte actif avec **`is_staff`** requis.
- **Administration Django** : `/admin/` pour la gestion des modèles (documents, partenaires, utilisateurs, etc.).

## Tableau de bord

- Vue d’ensemble : **nombre de documents** (hors archivés), **chiffre d’affaires TTC** agrégé sur les factures au statut « Payé », **activité récente** (derniers documents).

## Documents

- **Types** : facture, bon de commande, convention de prestation, convention de partenariat.
- **Hub de création** (`/documents/create/`) : choix du type puis redirection vers le **constructeur** (`/documents/new/<kind>/`).
- **Constructeur** : formulaire côté client (Alpine.js) avec **aperçu HTML live** (POST vers l’API de prévisualisation), lignes article, remise, TVA, dates, textes légaux / conventions selon le type.
- **Enregistrement** : sauvegarde JSON (`/documents/save/`) — création ou **mise à jour** si `document_id` est fourni ; numérotation automatique par type et année (ex. `IBH-2026-001`).
- **Liste** (`/documents/list/`) : recherche texte (numéro, partenaire), filtres par **partenaire** et **type**, pagination (10 par page). Actions : **télécharger PDF**, **modifier**, **archiver** (POST).
- **PDF** : génération serveur via **WeasyPrint** (`/documents/<id>/pdf/`), gabarits HTML dédiés par type sous `templates/documents/pdf/`.
- **Archivage** : statut archivé ; les documents archivés ne sont plus éditables dans le constructeur.

## Partenaires

- **Liste** avec pagination, **création** (`/partners/new/`), **édition** (`/partners/<id>/edit/`).
- Modèle **Partner** : coordonnées, raison sociale, pays, notes internes.
- Modèle **PartnerInteraction** (historique canal / résumé) : présent en base et admin ; pas d’écran dédié dans l’app Bridge pour l’instant.

## Configuration société

- **Singleton** `CompanyConfig` (pk logique 1) : raison sociale, nom commercial, slogan, logo, adresse, contacts, IBAN/BIC, mentions légales, etc.
- Écran **`/settings/company/`** (hors admin) pour la mise à jour ; valeurs exposées globalement via le **context processor** `company_config`.

## Technique transverse

- **Totaux** : service de calcul HT / TVA / TTC pour affichage et agrégations.
- **Prévisualisation** : rendu des mêmes templates que le PDF avec contexte « brouillon » à partir du JSON du formulaire.
- **Assets PDF** : templatetag pour chemins absolus fichiers (logos, etc.) adaptés à WeasyPrint.

## Interface utilisateur

- Layout **ibihub** : sidebar (navigation, lien Super admin, déconnexion), barre de recherche globale (liste documents), menu utilisateur, thème Tailwind + Alpine, fond « circuit ».
- **Responsive** : sidebar repliable sur mobile, tables scrollables où nécessaire.

---

*Dernière mise à jour : documentation générée à partir du dépôt Faturox.*
