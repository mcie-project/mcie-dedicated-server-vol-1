# Où trouver et publier l'ISO

Une ISO (environ 800 Mo) dépasse la limite de 100 Mo par fichier de GitHub : elle n'est **pas** dans le dépôt, mais dans les **Releases** :
https://github.com/mcie-project/mcie-dedicated-server-vol-1/releases

Chaque étiquette `vX.Y.Z` envoyée par `publier/publier-github.bat` (ou `.sh`) lance le workflow `.github/workflows/iso.yml` : l'ISO est construite puis jointe à la Release, avec les fichiers de `telechargements/`. Le workflow peut aussi être lancé à la main (*Actions › ISO › Run workflow*) : l'ISO est alors fournie en artefact pendant 30 jours.
