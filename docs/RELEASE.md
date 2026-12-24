## MCIE Dedicated Server Volume 1 2.0.1 pour Debian 13

**Nouveau en 2.0.1** : la Release est créée tout de suite avec l'application, la documentation et le kit ISO ; l'ISO y est ajoutée dès qu'elle est prête (20 à 30 minutes). L'ISO des anciennes versions peut être fabriquée depuis l'onglet Actions › Release › Run workflow. Cette version reprend tous les correctifs précédents, listés ci-dessous. Les anciennes versions restent disponibles dans les Releases.

| Fichier | Contenu |
|---|---|
| 💿 `mcie-dedicated-server-vol-1-2.0.1-debian13-amd64.iso` | **ISO d'installation** : Debian 13 + la solution |
| `mcie-dedicated-server-vol-1-2.0.1-debian13-amd64.iso.sha256` | somme de contrôle de l'ISO |
| 📦 `mcie-dedicated-server-vol-1-2.0.1-debian13.zip` | l'application pour une Debian 13 existante |
| 📘 `mcie-dedicated-server-vol-1-2.0.1-debian13-documentation-pdf-html.zip` | le guide en HTML et PDF |
| 🧰 `mcie-dedicated-server-vol-1-iso-kit-2.0.1-debian13.zip` | le kit pour construire l'ISO |
| `SHA256SUMS` | sommes de contrôle des zips |

**Installation :** copiez l'ISO sur une clé USB (Rufus en mode DD ou `dd`), démarrez dessus et suivez les écrans. Puis le **portail** `http://IP:6090` (puis les panneaux 9090, 8090, 7090).
**Mise à jour d'un serveur existant :** décompressez le zip de l'application et lancez `sudo sh install.sh`.

**Mémoire :** les trois serveurs en même temps (60 joueurs) : **19,5 Go minimum**, **32 Go conseillés**, 8 cœurs.
**Joueurs :** ARK : PC Steam et Epic · 7 Days to Die : PC Steam (PS5/Xbox Series en cross-play, 8 max.) · GTA RP : PC avec GTA V + FiveM.

### Correctifs inclus (toutes versions)

#### Version 2.0.1
- Release : elle est créée dès l'envoi de l'étiquette (texte, application, documentation, kit ISO), puis l'ISO y est ajoutée quand elle est prête (20 à 30 minutes). Avant, la Release n'apparaissait qu'à la toute fin, et pas du tout si l'ISO échouait.
- ISO des anciennes versions : Actions › Release › Run workflow, avec la version voulue (ex. v1.0.7), fabrique l'ISO de n'importe quelle version et l'ajoute à sa Release. Sans version indiquée : la plus récente.
- Fabrication de l'ISO plus fiable : téléchargement de la netinst Debian 13 avec deux adresses et des reprises, envoi de l'ISO avec trois essais ; en cas d'échec, la Release l'indique avec la marche à suivre.
- Serveurs inclus : MCIE ARK Server Manager 2.0.1, MCIE 7D2D Manager 2.0.1, MCIE GTA RP Manager 2.0.1.

#### Version 2.0.0
- Dépôt simplifié : moins de fichiers (README unique, plus de doublons .txt ni de zips dans le dépôt) ; la documentation HTML/PDF, les zips et l'ISO sont fabriqués par GitHub Actions (workflow unique « Release ») et joints à la Release. Les anciennes versions restent disponibles : historique, étiquettes v1.x et Releases conservés.
- Publication corrigée : un seul script publier-github.bat / .sh pour les quatre projets ; chaque zip est publié dans SON dépôt, reconnu d'après le contenu du zip (avant, des scripts de même nom pouvaient se remplacer dans Téléchargements et tout envoyer vers ARK Server Manager). Le script rétablit l'historique des anciennes versions s'il avait été retiré. Fichier .bat avec fins de ligne Windows (CRLF).
- Serveurs inclus : MCIE ARK Server Manager 2.0.0, MCIE 7D2D Manager 2.0.0, MCIE GTA RP Manager 2.0.0.
- Reprend toutes les corrections de la 1.0.3 (réglages conservés au redémarrage, personnages enregistrés avant chaque arrêt, message Steam corrigé, réseau local, clavier identique à chaque démarrage).

#### Version 1.0.3
- Serveurs mis à jour : MCIE ARK Server Manager 1.0.7, MCIE 7D2D Manager 1.0.7, MCIE GTA RP Manager 1.0.5 (réglages réappliqués avant chaque démarrage, monde et personnages enregistrés avant chaque arrêt, message Steam corrigé, ligne « Réseau local (LAN) » dans chaque panneau). Voir le CHANGELOG de chaque serveur.
- Portail (port 6090) — Diagnostic réseau : les ports affichés sont ceux réellement configurés dans chaque panneau (fichier ports.json) et non plus des valeurs fixes ; nouvelle colonne « Se connecter en réseau local » (adresse et commande pour ARK, 7 Days to Die et FiveM) ; l'adresse publique est cherchée en tâche de fond : la section s'affiche immédiatement, même sans Internet (avant : attente ou « Diagnostic indisponible »).
- Arrêt et redémarrage depuis le portail : chaque serveur enregistre maintenant le monde et les personnages avant de s'arrêter (ExecStop des services).
- Clavier identique à chaque démarrage : la disposition choisie à l'installation de l'ISO (AZERTY français par défaut) est réappliquée par le service mcie-clavier sur toutes les consoles et enregistrée dans l'initramfs ; elle ne revient plus en QWERTY.

#### Version 1.0.2
- ISO : configuration réseau manuelle obligatoire pendant l'installation (adresse IP fixe, masque, passerelle, DNS ; DHCP désactivé).
- Premier démarrage : affichage et modification de la configuration réseau ; sans Internet, choix « Modifier la configuration réseau ».
- Serveurs mis à jour : MCIE ARK Server Manager 1.0.6, MCIE 7D2D Manager 1.0.6, MCIE GTA RP Manager 1.0.4.
- Guide : étape « Réseau » de l'installation et du premier démarrage.

#### Version 1.0.1
- Serveurs mis à jour : MCIE ARK Server Manager 1.0.5, MCIE 7D2D Manager 1.0.5, MCIE GTA RP Manager 1.0.3.
- ARK : nom du serveur et nombre de joueurs passés sur la ligne de commande et réappliqués avant chaque démarrage (ARK réécrit ses fichiers en s'arrêtant) ; adresse d'écoute fixée (plus de doublon dans la liste LAN).
- 7 Days to Die : serverconfig.xml vérifié et recopié avant chaque démarrage.
- GTA RP : le titre de la liste FiveM (sv_projectName) suit le nom du serveur au lieu du nom de la recette.
- Portail : diagnostic réseau (adresse locale, adresse publique, ports du jeu à l'écoute).
- Guide : dépannage « délai dépassé » en ligne.

#### Version 1.0.0
- Première version de MCIE Dedicated Server Volume 1 : réunit MCIE ARK Server Manager 1.0.4, MCIE 7D2D Manager 1.0.4 et MCIE GTA RP Manager 1.0.2 sur une même machine Debian 13.
- Portail d'administration commun (port 6090) : état et mémoire de chaque serveur ; démarrage, arrêt, redémarrage et démarrage automatique de chaque serveur séparément ; calculateur de configuration pour plusieurs serveurs en même temps ; ports.
- ISO Debian 13 : choix des serveurs, 20 joueurs par serveur par défaut, configuration nécessaire pour les faire tourner en même temps, clavier AZERTY français présélectionné ; assistant du premier démarrage.
- Installation commune `install.sh` : ajout d'un serveur plus tard (`--servers`), mise à jour (`--panels-only`).
- Guide d'installation et d'utilisation (Markdown, HTML, PDF) avec la configuration minimum pour 20 joueurs par serveur, seul, à deux ou à trois ; guides des trois serveurs.

Correctifs des serveurs ARK, 7 Days to Die et GTA RP : voir le README du dépôt, section « Correctifs ».
