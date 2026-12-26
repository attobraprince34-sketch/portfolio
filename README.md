# Portfolio d'Attobra Prince

Site personnel en Django 5.2, administré avec [Kora](https://github.com/attobraprince34-sketch/kora).
Animations : WebGL, GSAP, Lenis et Matter.js, servis par le site lui-même.

## Lancer en local

```powershell
uv sync
uv run python manage.py migrate
uv run python manage.py seed_portfolio     # contenu de départ, une seule fois
uv run python manage.py createsuperuser
uv run python manage.py runserver
```

Site : http://127.0.0.1:8000 · Admin : http://127.0.0.1:8000/admin/

## Modifier le contenu

| Dans l'admin | Effet sur le site |
|---|---|
| Compétences | Une pastille de plus dans la section Compétences |
| Catégories de compétences | Un filtre et une couleur |
| Catégories, « ce que je fais à ce niveau » rempli | Une couche dans « De l'écran au serveur » |
| Projets, « à la une » coché | Un panneau plein écran |
| Projets, « à la une » décoché | Une ligne dans « Et aussi » |
| Projets, « visible » décoché | Masqué (utile pour les projets clients) |
| Projets, « capture mobile » | Un téléphone devant l'image |
| Projets, « étapes » | Un schéma animé quand il n'y a pas d'image |
| Projets, « statut » | Une mention, par exemple « Bientôt en ligne » |
| Parcours | Une étape d'expérience ou de formation |
| Projets, « sur le CV » | Le projet apparaît dans le CV |
| CV : certifications, langues, etc. | Colonne de droite du CV |
| Profil, rubrique « CV à télécharger » | Nom complet, téléphone, profil et photo du CV |
| Profil | Nom, textes, photo (transformée en particules), liens |

Les images (4 Mo maximum) sont converties en WebP et stockées dans la base de données.

Le CV (`/cv.pdf`) est généré à partir de l'admin à chaque téléchargement. Il réduit légèrement le
texte pour tenir sur une page, puis passe à deux pages si le contenu est trop long.

## Mettre en ligne (Vercel et Neon)

1. `npx vercel login`, puis `npx vercel link` dans ce dossier.
2. Sur vercel.com, dans le projet : **Storage**, créer une base **Neon Postgres** et la relier au
   projet. Elle doit fournir la variable `DATABASE_URL`.
3. Dans **Settings, Environment Variables** (environnement Production), ajouter :
   - `SECRET_KEY` : `uv run python -c "import secrets; print(secrets.token_urlsafe(60))"`
   - `ADMIN_USERNAME` et `ADMIN_PASSWORD` : ton compte admin, créé au premier déploiement
   - `CV_PHONE` (facultatif) : le téléphone à afficher sur le CV, à définir avant le premier
     déploiement ou à saisir ensuite dans l'admin
   - `ALLOWED_HOSTS` : seulement avec un nom de domaine personnel
4. `npx vercel --prod`

`build.py` applique les migrations, charge le contenu initial si la base est vide et crée le compte
admin s'il n'en existe aucun. Les modifications faites dans l'admin ne sont jamais écrasées.
Une fois le compte créé, supprimer `ADMIN_PASSWORD` des variables.

## Vérifier

```powershell
uv run ruff check .
uv run python manage.py test
```
