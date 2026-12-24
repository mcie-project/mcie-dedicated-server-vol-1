# Publier les projets MCIE sur GitHub

Un **seul** script pour les quatre projets. Il publie chaque zip dans **son** dépôt : le dépôt est reconnu d'après le contenu du zip, jamais d'après le nom du script.

| Zip | Dépôt |
|---|---|
| `MCIE-ARK-Server-Manager-2.0.0-Debian13-depot-github-final.zip` | https://github.com/mcie-project/mcie-ark-server-manager |
| `MCIE-7D2D-Manager-2.0.0-Debian13-depot-github-final.zip` | https://github.com/mcie-project/mcie-7d2d-manager |
| `MCIE-GTA-RP-Manager-2.0.0-Debian13-depot-github-final.zip` | https://github.com/mcie-project/mcie-gtarp-manager |
| `MCIE-Dedicated-Server-Vol-1-2.0.0-Debian13-depot-github-final.zip` | https://github.com/mcie-project/mcie-dedicated-server-vol-1 |

1. Installez **Git pour Windows** si besoin : https://git-scm.com/download/win
2. Mettez les zips à publier dans le **même dossier** que `publier-github.bat` et `publier-github.sh`.
3. **Double-cliquez sur `publier-github.bat`**. La connexion GitHub s'ouvre dans le navigateur (compte `mcie-project`).
   Pour un seul projet : glissez son zip sur `publier-github.bat`. Linux : `sh publier-github.sh`
4. Le script affiche pour chaque zip : `Projet : … -> https://github.com/mcie-project/…`. Vérifiez que c'est le bon dépôt.
5. **Les anciennes versions restent sur GitHub** : chaque version s'ajoute par-dessus (historique, étiquettes et Releases conservés). Si l'historique avait été retiré de la branche `main` par une publication précédente (cas d'ARK en 2.0.0), le script le rétablit : tapez `OUI` pour confirmer.
6. L'étiquette `v2.0.0` lance la fabrication de l'ISO et de la Release (onglet **Actions**, 20 à 30 minutes).

En fin de traitement, le script affiche « Publiés » et « Non publiés ». En cas d'erreur, copiez le message (sans mot de passe ni jeton).
