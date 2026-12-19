# Publier MCIE Dedicated Server Volume 1 sur GitHub

Même méthode que **MCIE Mail** et **MCIE Server** : Git seulement, connexion GitHub par le navigateur.

## Ce qu'il faut
- **Git pour Windows** (https://git-scm.com/download/win), ou `sudo apt install git` sous Linux.
- Le dépôt https://github.com/mcie-project/mcie-dedicated-server-vol-1. S'il n'existe pas, créez-le sur https://github.com/new : propriétaire `mcie-project`, nom `mcie-dedicated-server-vol-1`, **Public**, **sans** README ni licence.
- Le zip du dépôt : `MCIE-Dedicated-Server-Vol-1-1.0.2-Debian13-depot-github-final.zip`.

## Windows
1. Mettez le zip dans le dossier `publier\`, à côté de `publier-github.bat` (ou dans le dossier juste au-dessus).
2. Double-cliquez sur **`publier-github.bat`**. Vous pouvez aussi glisser le zip sur ce fichier.
3. Au premier envoi, la **connexion GitHub s'ouvre dans le navigateur** (Git Credential Manager) : connectez-vous avec le compte `mcie-project`. Une connexion Google fonctionne.
4. Le script envoie le contenu du zip dans un nouveau commit, puis l'étiquette `v1.0.2`.

## Linux
```
sh publier/publier-github.sh MCIE-Dedicated-Server-Vol-1-1.0.2-Debian13-depot-github-final.zip
```
Git demande l'utilisateur et un jeton d'accès (« Personal access token », cases `repo` et `workflow`). Le script ne stocke rien.

## Ensuite : l'ISO et la Release
L'étiquette `v1.0.2` lance le workflow **ISO** : https://github.com/mcie-project/mcie-dedicated-server-vol-1/actions (15 à 25 minutes).
La Release « MCIE Dedicated Server Volume 1 v1.0.2 pour Debian 13 » est alors créée toute seule, avec :
- l'ISO `mcie-dedicated-server-vol-1-1.0.2-debian13-amd64.iso` et son `.sha256` ;
- les fichiers de `telechargements/` : application, documentation PDF/HTML, kit ISO, `SHA256SUMS`.

Si la construction échoue, le journal est affiché à l'étape « Journal de construction » du workflow.

## Nouvelle version
1. Changez `VERSION="…"` dans `mcie-dedicated-server-vol-1/install.sh` et dans `mcie-dedicated-server-vol-1/panel/app.py`.
2. Ajoutez la version dans `CHANGELOG.md` et un fichier `RELEASE-vX.Y.Z.md`.
3. Lancez `bash scripts/construire-telechargements.sh`, puis faites le zip du dépôt et publiez-le comme ci-dessus.
