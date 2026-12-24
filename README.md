<p align="center"><img src="artwork/wallpaper-1920x1080.png" alt="MCIE Dedicated Server Volume 1" width="100%"></p>

# MCIE Dedicated Server Volume 1 2.0.1 pour Debian 13

Serveur dédié **ARK: Survival Evolved**, **7 Days to Die** et **GTA RP** (FiveM) — trois serveurs indépendants sur une seule machine, 20 joueurs chacun pour Debian 13 « trixie » : ISO d'installation prête à l'emploi, assistant du premier démarrage et **portail** `http://IP:6090` (puis les panneaux 9090, 8090, 7090) en français (utilisateur `admin`).

Projet de Serge Martins · Martins & Cie · [inframcie.fr](https://inframcie.fr) · [LinkedIn](https://www.linkedin.com/in/serge-martins-142507a3) · compte GitHub [mcie-project](https://github.com/mcie-project)

## Télécharger

Tout est dans les **[Releases](https://github.com/mcie-project/mcie-dedicated-server-vol-1/releases/latest)** :

| Fichier | Pour |
|---|---|
| `mcie-dedicated-server-vol-1-2.0.1-debian13-amd64.iso` | installer une machine neuve (clé USB : Rufus en mode DD, Ventoy ou `dd`) |
| `mcie-dedicated-server-vol-1-2.0.1-debian13.zip` | installer sur une Debian 13 existante |
| `mcie-dedicated-server-vol-1-2.0.1-debian13-documentation-pdf-html.zip` | le guide en HTML et PDF |
| `mcie-dedicated-server-vol-1-iso-kit-2.0.1-debian13.zip` | construire l'ISO soi-même |

## Installer

**Avec l'ISO (recommandé) :** démarrez sur la clé USB et suivez les écrans (adresse IP fixe, clavier AZERTY présélectionné). Au premier démarrage tout s'installe seul (journal : `sudo tail -f /var/log/mcie-ds-install.log`). Ouvrez ensuite le **portail** `http://IP:6090` (puis les panneaux 9090, 8090, 7090).

**Sur une Debian 13 existante :**
```
unzip mcie-dedicated-server-vol-1-2.0.1-debian13.zip && cd mcie-dedicated-server-vol-1-2.0.1
sudo sh install.sh --servers ark,7d2d,gtarp --start
```
Relancer `sudo sh install.sh` d'une nouvelle version **met à jour** l'installation (réglages, mots de passe, mondes et personnages conservés).

## À savoir

- **Mémoire :** les trois serveurs en même temps (60 joueurs) : **19,5 Go minimum**, **32 Go conseillés**, 8 cœurs. Calcul détaillé dans le [guide](docs/GUIDE-MCIE-DEDICATED-SERVER-VOL-1.md), pendant l'installation et dans le panneau.
- **Joueurs :** ARK : PC Steam et Epic · 7 Days to Die : PC Steam (PS5/Xbox Series en cross-play, 8 max.) · GTA RP : PC avec GTA V + FiveM.
- **Ports :** ARK 7777-7778/UDP + 27015/UDP · 7 Days to Die 26900/TCP+UDP + 26901-26903/UDP · GTA RP 30120/TCP+UDP. Portail 6090 et panneaux 9090, 8090, 7090 : réseau local uniquement.
- **Services :** portail `mcie-ds-portail` (port 6090) et les services de chaque serveur.

## Correctifs

Tous les correctifs depuis la première version (le plus récent en premier). Les anciennes versions restent téléchargeables dans les [Releases](https://github.com/mcie-project/mcie-dedicated-server-vol-1/releases) ; pour ajouter l'ISO à une ancienne version : onglet **Actions › Release › Run workflow**, version voulue (ex. `v1.0.7`).

### Version 2.0.1
- Release : elle est créée dès l'envoi de l'étiquette (texte, application, documentation, kit ISO), puis l'ISO y est ajoutée quand elle est prête (20 à 30 minutes). Avant, la Release n'apparaissait qu'à la toute fin, et pas du tout si l'ISO échouait.
- ISO des anciennes versions : Actions › Release › Run workflow, avec la version voulue (ex. v1.0.7), fabrique l'ISO de n'importe quelle version et l'ajoute à sa Release. Sans version indiquée : la plus récente.
- Fabrication de l'ISO plus fiable : téléchargement de la netinst Debian 13 avec deux adresses et des reprises, envoi de l'ISO avec trois essais ; en cas d'échec, la Release l'indique avec la marche à suivre.
- Serveurs inclus : MCIE ARK Server Manager 2.0.1, MCIE 7D2D Manager 2.0.1, MCIE GTA RP Manager 2.0.1.

### Version 2.0.0
- Dépôt simplifié : moins de fichiers (README unique, plus de doublons .txt ni de zips dans le dépôt) ; la documentation HTML/PDF, les zips et l'ISO sont fabriqués par GitHub Actions (workflow unique « Release ») et joints à la Release. Les anciennes versions restent disponibles : historique, étiquettes v1.x et Releases conservés.
- Publication corrigée : un seul script publier-github.bat / .sh pour les quatre projets ; chaque zip est publié dans SON dépôt, reconnu d'après le contenu du zip (avant, des scripts de même nom pouvaient se remplacer dans Téléchargements et tout envoyer vers ARK Server Manager). Le script rétablit l'historique des anciennes versions s'il avait été retiré. Fichier .bat avec fins de ligne Windows (CRLF).
- Serveurs inclus : MCIE ARK Server Manager 2.0.0, MCIE 7D2D Manager 2.0.0, MCIE GTA RP Manager 2.0.0.
- Reprend toutes les corrections de la 1.0.3 (réglages conservés au redémarrage, personnages enregistrés avant chaque arrêt, message Steam corrigé, réseau local, clavier identique à chaque démarrage).

### Version 1.0.3
- Serveurs mis à jour : MCIE ARK Server Manager 1.0.7, MCIE 7D2D Manager 1.0.7, MCIE GTA RP Manager 1.0.5 (réglages réappliqués avant chaque démarrage, monde et personnages enregistrés avant chaque arrêt, message Steam corrigé, ligne « Réseau local (LAN) » dans chaque panneau). Voir le CHANGELOG de chaque serveur.
- Portail (port 6090) — Diagnostic réseau : les ports affichés sont ceux réellement configurés dans chaque panneau (fichier ports.json) et non plus des valeurs fixes ; nouvelle colonne « Se connecter en réseau local » (adresse et commande pour ARK, 7 Days to Die et FiveM) ; l'adresse publique est cherchée en tâche de fond : la section s'affiche immédiatement, même sans Internet (avant : attente ou « Diagnostic indisponible »).
- Arrêt et redémarrage depuis le portail : chaque serveur enregistre maintenant le monde et les personnages avant de s'arrêter (ExecStop des services).
- Clavier identique à chaque démarrage : la disposition choisie à l'installation de l'ISO (AZERTY français par défaut) est réappliquée par le service mcie-clavier sur toutes les consoles et enregistrée dans l'initramfs ; elle ne revient plus en QWERTY.

### Version 1.0.2
- ISO : configuration réseau manuelle obligatoire pendant l'installation (adresse IP fixe, masque, passerelle, DNS ; DHCP désactivé).
- Premier démarrage : affichage et modification de la configuration réseau ; sans Internet, choix « Modifier la configuration réseau ».
- Serveurs mis à jour : MCIE ARK Server Manager 1.0.6, MCIE 7D2D Manager 1.0.6, MCIE GTA RP Manager 1.0.4.
- Guide : étape « Réseau » de l'installation et du premier démarrage.

### Version 1.0.1
- Serveurs mis à jour : MCIE ARK Server Manager 1.0.5, MCIE 7D2D Manager 1.0.5, MCIE GTA RP Manager 1.0.3.
- ARK : nom du serveur et nombre de joueurs passés sur la ligne de commande et réappliqués avant chaque démarrage (ARK réécrit ses fichiers en s'arrêtant) ; adresse d'écoute fixée (plus de doublon dans la liste LAN).
- 7 Days to Die : serverconfig.xml vérifié et recopié avant chaque démarrage.
- GTA RP : le titre de la liste FiveM (sv_projectName) suit le nom du serveur au lieu du nom de la recette.
- Portail : diagnostic réseau (adresse locale, adresse publique, ports du jeu à l'écoute).
- Guide : dépannage « délai dépassé » en ligne.

### Version 1.0.0
- Première version de MCIE Dedicated Server Volume 1 : réunit MCIE ARK Server Manager 1.0.4, MCIE 7D2D Manager 1.0.4 et MCIE GTA RP Manager 1.0.2 sur une même machine Debian 13.
- Portail d'administration commun (port 6090) : état et mémoire de chaque serveur ; démarrage, arrêt, redémarrage et démarrage automatique de chaque serveur séparément ; calculateur de configuration pour plusieurs serveurs en même temps ; ports.
- ISO Debian 13 : choix des serveurs, 20 joueurs par serveur par défaut, configuration nécessaire pour les faire tourner en même temps, clavier AZERTY français présélectionné ; assistant du premier démarrage.
- Installation commune `install.sh` : ajout d'un serveur plus tard (`--servers`), mise à jour (`--panels-only`).
- Guide d'installation et d'utilisation (Markdown, HTML, PDF) avec la configuration minimum pour 20 joueurs par serveur, seul, à deux ou à trois ; guides des trois serveurs.

<details><summary><b>Correctifs du serveur MCIE ARK Server Manager</b> (inclus dans le Volume 1)</summary>

#### Version 2.0.1
- Release : elle est créée dès l'envoi de l'étiquette (texte, application, documentation, kit ISO), puis l'ISO y est ajoutée quand elle est prête (20 à 30 minutes). Avant, la Release n'apparaissait qu'à la toute fin, et pas du tout si l'ISO échouait.
- ISO des anciennes versions : Actions › Release › Run workflow, avec la version voulue (ex. v1.0.7), fabrique l'ISO de n'importe quelle version et l'ajoute à sa Release. Sans version indiquée : la plus récente.
- Fabrication de l'ISO plus fiable : téléchargement de la netinst Debian 13 avec deux adresses et des reprises, envoi de l'ISO avec trois essais ; en cas d'échec, la Release l'indique avec la marche à suivre.

#### Version 2.0.0
- Dépôt simplifié : moins de fichiers (README unique, plus de doublons .txt ni de zips dans le dépôt) ; la documentation HTML/PDF, les zips et l'ISO sont fabriqués par GitHub Actions (workflow unique « Release ») et joints à la Release. Les anciennes versions restent disponibles : historique, étiquettes v1.x et Releases conservés.
- Publication corrigée : un seul script publier-github.bat / .sh pour les quatre projets ; chaque zip est publié dans SON dépôt, reconnu d'après le contenu du zip (avant, des scripts de même nom pouvaient se remplacer dans Téléchargements et tout envoyer vers ARK Server Manager). Le script rétablit l'historique des anciennes versions s'il avait été retiré. Fichier .bat avec fins de ligne Windows (CRLF).
- Reprend toutes les corrections de la 1.0.7 (réglages conservés au redémarrage, personnages enregistrés avant chaque arrêt, message Steam corrigé, réseau local, clavier identique à chaque démarrage).

#### Version 1.0.7
- Message Steam au démarrage corrigé (« [S_API FAIL] SteamAPI_Init() failed », « steamclient.so » introuvable) : avant chaque démarrage, steam_appid.txt (346110) est créé et ~/.steam/sdk64 et sdk32 pointent vers le steamclient.so de SteamCMD ; le serveur s'authentifie correctement auprès de Steam (liste des serveurs, LAN, identité des joueurs).
- Réglages conservés : le panneau garde une copie de référence de GameUserSettings.ini et Game.ini (/var/lib/mcie-ark/config) et la réapplique avant CHAQUE démarrage (ExecStartPre), quel que soit le moyen de redémarrage (panneau, portail, systemctl, extinction). ARK réécrivait ses fichiers en s'arrêtant, ce qui remettait des valeurs par défaut.
- Personnages conservés : avant chaque arrêt, le monde et les personnages sont enregistrés par RCON (saveworld, ExecStop) ; copie de sécurité des sauvegardes (SavedArks) avant chaque démarrage, 5 dernières gardées dans /var/lib/mcie-ark/sauvegardes-monde. Sauvegarde automatique toutes les 10 minutes pour les nouvelles installations.
- Réseau local : l'adresse d'écoute (MultiHome) n'est plus imposée, ce qui empêchait le serveur d'apparaître dans l'onglet LAN du jeu ; elle reste réglable dans l'onglet Lancement. Nouvelle ligne « Réseau local (LAN) » dans le tableau de bord : adresse à utiliser et ports ; fichier ports.json lu par le portail du Volume 1.
- Clavier identique à chaque démarrage : la disposition choisie à l'installation de l'ISO (AZERTY français par défaut) est réappliquée par le service mcie-clavier sur toutes les consoles, et enregistrée dans l'initramfs ; elle ne revient plus en QWERTY.

#### Version 1.0.6
- ISO : configuration réseau manuelle obligatoire pendant l'installation (adresse IP fixe, masque, passerelle et DNS demandés ; DHCP désactivé). Un serveur de jeu garde ainsi toujours la même adresse pour les redirections de ports.
- Premier démarrage : l'assistant affiche la configuration réseau (carte, adresse, passerelle, DNS) et permet de la modifier ; sans Internet, il propose « Modifier la configuration réseau ».
- Guide : étape « Réseau » de l'installation (valeurs à saisir, exemples Freebox et routeur TP-Link).

#### Version 1.0.5
- Nom du serveur et nombre de joueurs toujours appliqués : SessionName et MaxPlayers lus dans GameUserSettings.ini et passés sur la ligne de commande à chaque démarrage.
- Réglages enregistrés pendant que le serveur tourne : conservés et réappliqués juste avant le prochain démarrage (ARK réécrit GameUserSettings.ini en s'arrêtant). Nouveau service ExecStartPre (--prepare-start).
- Adresse d'écoute (MultiHome) fixée sur l'adresse principale de la machine : le serveur n'apparaît plus en double dans la liste LAN.
- Guide : dépannage « délai dépassé » en ligne (redirections de ports Freebox + routeur TP-Link, NAT loopback, IPv4 fullstack).

#### Version 1.0.4
- Panneau web sur un port propre à chaque projet : 9090/TCP (au lieu de 8090). La mise à jour d'une installation existante (`sudo sh install.sh`) applique le nouveau port automatiquement.

#### Version 1.0.3
- Clavier : la disposition est demandée pendant l'installation de l'ISO, avec Français (AZERTY) présélectionné ; elle est appliquée au système installé (paquets console-setup et keyboard-configuration) et l'assistant du premier démarrage l'affiche, permet de la tester et de la changer avant la saisie des mots de passe.
- Correction : le numéro de version n'est plus remplacé par celui de Debian dans l'installation.

#### Version 1.0.2
- Dépôt organisé comme MCIE Mail et MCIE Server : application dans `mcie-ark-server-manager/`, `iso/construire-iso.sh`, `iso/mcie/`, `telechargements/` (application, documentation, kit ISO, SHA256SUMS), documentation HTML et PDF, publication Git avec `publier/publier-github.bat` et `.sh`, workflow `iso.yml` (étiquette v* → ISO + Release).
- `sudo sh install.sh` fonctionne (relance automatique avec bash).
- Correction de la construction de l'ISO : reconstruction selon la méthode officielle Debian (amorçage BIOS isolinux, UEFI efi.img, clé USB hybride). La version 1.0.1 échouait à l'étape « Construction de l'ISO ».

#### Version 1.0.1
- Release GitHub complète, créée depuis le site GitHub : la publication d'une release construit l'ISO et y ajoute les sommes SHA256, l'archive de la solution et le guide.
- Publication : test des droits d'écriture du jeton avant l'envoi, et explication claire de l'erreur « Resource not accessible by personal access token ».
- Publication sur GitHub sans Git, depuis Windows (`PUBLIER-WINDOWS.bat`, double-clic) ou Linux (`bash PUBLIER-LINUX.sh`) : envoi du dépôt, fiche GitHub et release.
- Mode d'emploi `PUBLIER.md` (Windows ou téléversement par le site).

#### Version 1.0.0
- Première version : ISO Debian 13, écrans de calcul de la RAM dans l'installeur, assistant du premier démarrage, panneau web, guide.

</details>

<details><summary><b>Correctifs du serveur MCIE 7D2D Manager</b> (inclus dans le Volume 1)</summary>

#### Version 2.0.1
- Release : elle est créée dès l'envoi de l'étiquette (texte, application, documentation, kit ISO), puis l'ISO y est ajoutée quand elle est prête (20 à 30 minutes). Avant, la Release n'apparaissait qu'à la toute fin, et pas du tout si l'ISO échouait.
- ISO des anciennes versions : Actions › Release › Run workflow, avec la version voulue (ex. v1.0.7), fabrique l'ISO de n'importe quelle version et l'ajoute à sa Release. Sans version indiquée : la plus récente.
- Fabrication de l'ISO plus fiable : téléchargement de la netinst Debian 13 avec deux adresses et des reprises, envoi de l'ISO avec trois essais ; en cas d'échec, la Release l'indique avec la marche à suivre.

#### Version 2.0.0
- Dépôt simplifié : moins de fichiers (README unique, plus de doublons .txt ni de zips dans le dépôt) ; la documentation HTML/PDF, les zips et l'ISO sont fabriqués par GitHub Actions (workflow unique « Release ») et joints à la Release. Les anciennes versions restent disponibles : historique, étiquettes v1.x et Releases conservés.
- Publication corrigée : un seul script publier-github.bat / .sh pour les quatre projets ; chaque zip est publié dans SON dépôt, reconnu d'après le contenu du zip (avant, des scripts de même nom pouvaient se remplacer dans Téléchargements et tout envoyer vers ARK Server Manager). Le script rétablit l'historique des anciennes versions s'il avait été retiré. Fichier .bat avec fins de ligne Windows (CRLF).
- Reprend toutes les corrections de la 1.0.7 (réglages conservés au redémarrage, personnages enregistrés avant chaque arrêt, message Steam corrigé, réseau local, clavier identique à chaque démarrage).

#### Version 1.0.7
- Message Steam au démarrage corrigé (« [S_API FAIL] SteamAPI_Init() failed », « steamclient.so » introuvable) : avant chaque démarrage, steam_appid.txt (251570) est créé et ~/.steam/sdk64 et sdk32 pointent vers le steamclient.so de SteamCMD ou du jeu ; le serveur s'authentifie correctement auprès de Steam (liste des serveurs, LAN, identité des joueurs).
- Personnages conservés : avant chaque arrêt (panneau, portail, extinction), le monde est enregistré et le serveur arrêté proprement par telnet (saveworld puis shutdown, ExecStop). Un arrêt brutal pouvait faire perdre le personnage.
- PersistentPlayerProfiles activé (chaque joueur retrouve toujours le même personnage), UserDataFolder fixé et GameName toujours écrit : ajoutés automatiquement avant le démarrage s'ils manquent, sans changer la partie existante.
- Copie de sécurité des personnages (dossiers Player) avant chaque démarrage, 10 dernières gardées dans /var/lib/mcie-7d2d/sauvegardes-personnages. Avertissement dans le panneau : changer le nom de la partie, le monde, la graine ou la taille démarre une nouvelle partie.
- Réseau local : nouvelle ligne « Réseau local (LAN) » dans le tableau de bord (adresse, port, onglet LAN ou « Se connecter à l'IP ») ; fichier ports.json lu par le portail du Volume 1.
- Clavier identique à chaque démarrage : la disposition choisie à l'installation de l'ISO (AZERTY français par défaut) est réappliquée par le service mcie-clavier sur toutes les consoles, et enregistrée dans l'initramfs ; elle ne revient plus en QWERTY.

#### Version 1.0.6
- ISO : configuration réseau manuelle obligatoire pendant l'installation (adresse IP fixe, masque, passerelle et DNS demandés ; DHCP désactivé). Un serveur de jeu garde ainsi toujours la même adresse pour les redirections de ports.
- Premier démarrage : l'assistant affiche la configuration réseau (carte, adresse, passerelle, DNS) et permet de la modifier ; sans Internet, il propose « Modifier la configuration réseau ».
- Guide : étape « Réseau » de l'installation (valeurs à saisir, exemples Freebox et routeur TP-Link).

#### Version 1.0.5
- Avant chaque démarrage (ExecStartPre --prepare-start) : serverconfig.xml est vérifié, recopié dans le dossier du serveur et start.sh régénéré, pour que le nom et le nombre de joueurs du panneau soient toujours appliqués.
- Fichier invalide : reprise de la dernière sauvegarde valide au lieu de démarrer avec les réglages par défaut (« My Game Host »).
- Guide : dépannage « délai dépassé » en ligne (redirections de ports Freebox + routeur TP-Link, NAT loopback, IPv4 fullstack).

#### Version 1.0.4
- Panneau web sur un port propre à chaque projet : 8090/TCP (au lieu de 8091). La mise à jour d'une installation existante (`sudo sh install.sh`) applique le nouveau port automatiquement.

#### Version 1.0.3
- Clavier : la disposition est demandée pendant l'installation de l'ISO, avec Français (AZERTY) présélectionné ; elle est appliquée au système installé (paquets console-setup et keyboard-configuration) et l'assistant du premier démarrage l'affiche, permet de la tester et de la changer avant la saisie des mots de passe.
- Correction : le numéro de version n'est plus remplacé par celui de Debian dans l'installation.

#### Version 1.0.2
- Dépôt organisé comme MCIE Mail et MCIE Server : application dans `mcie-7d2d-manager/`, `iso/construire-iso.sh`, `iso/mcie/`, `telechargements/` (application, documentation, kit ISO, SHA256SUMS), documentation HTML et PDF, publication Git avec `publier/publier-github.bat` et `.sh`, workflow `iso.yml` (étiquette v* → ISO + Release).
- `sudo sh install.sh` fonctionne (relance automatique avec bash).
- Correction de la construction de l'ISO : reconstruction selon la méthode officielle Debian (amorçage BIOS isolinux, UEFI efi.img, clé USB hybride). La version 1.0.1 échouait à l'étape « Construction de l'ISO ».

#### Version 1.0.1
- Release GitHub complète, créée depuis le site GitHub : la publication d'une release construit l'ISO et y ajoute les sommes SHA256, l'archive de la solution et le guide.
- Publication : test des droits d'écriture du jeton avant l'envoi, et explication claire de l'erreur « Resource not accessible by personal access token ».
- Publication sur GitHub sans Git, depuis Windows (`PUBLIER-WINDOWS.bat`, double-clic) ou Linux (`bash PUBLIER-LINUX.sh`) : envoi du dépôt, fiche GitHub et release.
- Mode d'emploi `PUBLIER.md` (Windows ou téléversement par le site).

#### Version 1.0.0
- Première version : ISO Debian 13, écrans de calcul de la RAM, du cross-play et du monde dans l'installeur, assistant du premier démarrage, panneau web, guide.

</details>

<details><summary><b>Correctifs du serveur MCIE GTA RP Manager</b> (inclus dans le Volume 1)</summary>

#### Version 2.0.1
- Release : elle est créée dès l'envoi de l'étiquette (texte, application, documentation, kit ISO), puis l'ISO y est ajoutée quand elle est prête (20 à 30 minutes). Avant, la Release n'apparaissait qu'à la toute fin, et pas du tout si l'ISO échouait.
- ISO des anciennes versions : Actions › Release › Run workflow, avec la version voulue (ex. v1.0.7), fabrique l'ISO de n'importe quelle version et l'ajoute à sa Release. Sans version indiquée : la plus récente.
- Fabrication de l'ISO plus fiable : téléchargement de la netinst Debian 13 avec deux adresses et des reprises, envoi de l'ISO avec trois essais ; en cas d'échec, la Release l'indique avec la marche à suivre.

#### Version 2.0.0
- Dépôt simplifié : moins de fichiers (README unique, plus de doublons .txt ni de zips dans le dépôt) ; la documentation HTML/PDF, les zips et l'ISO sont fabriqués par GitHub Actions (workflow unique « Release ») et joints à la Release. Les anciennes versions restent disponibles : historique, étiquettes v1.x et Releases conservés.
- Publication corrigée : un seul script publier-github.bat / .sh pour les quatre projets ; chaque zip est publié dans SON dépôt, reconnu d'après le contenu du zip (avant, des scripts de même nom pouvaient se remplacer dans Téléchargements et tout envoyer vers ARK Server Manager). Le script rétablit l'historique des anciennes versions s'il avait été retiré. Fichier .bat avec fins de ligne Windows (CRLF).
- Reprend toutes les corrections de la 1.0.5 (réglages conservés au redémarrage, personnages enregistrés avant chaque arrêt, message Steam corrigé, réseau local, clavier identique à chaque démarrage).

#### Version 1.0.5
- Message Steam au démarrage de FXServer (clé steam_webApiKey absente) : « set steam_webApiKey none » ajouté automatiquement s'il manque ; les joueurs restent identifiés par leur licence (identifiant « license », utilisé par ESX et QBCore).
- Réglages conservés : les directives enregistrées depuis le panneau (nom, joueurs, sets…) sont mémorisées (/var/lib/mcie-gtarp/reglages-panneau.json) et réappliquées dans server.cfg avant chaque démarrage (ExecStartPre) si elles ont été modifiées ou effacées. Les mots de passe et clés ne sont jamais copiés.
- Personnages conservés : avant chaque arrêt (panneau, portail, extinction), les joueurs sont déconnectés proprement (txaKickAll par RCON local, ExecStop) pour que ESX / QBCore enregistrent leurs personnages en base ; mot de passe RCON aléatoire ajouté automatiquement ; arrêt par SIGINT avec 120 s de délai ; FXServer démarre après MariaDB (Wants=mariadb.service).
- Réseau local : nouvelle ligne « Réseau local (LAN) » dans le tableau de bord (F8 › connect IP:port) ; fichier ports.json lu par le portail du Volume 1.
- Clavier identique à chaque démarrage : la disposition choisie à l'installation de l'ISO (AZERTY français par défaut) est réappliquée par le service mcie-clavier sur toutes les consoles, et enregistrée dans l'initramfs ; elle ne revient plus en QWERTY.

#### Version 1.0.4
- ISO : configuration réseau manuelle obligatoire pendant l'installation (adresse IP fixe, masque, passerelle et DNS demandés ; DHCP désactivé). Un serveur de jeu garde ainsi toujours la même adresse pour les redirections de ports.
- Premier démarrage : l'assistant affiche la configuration réseau (carte, adresse, passerelle, DNS) et permet de la modifier ; sans Internet, il propose « Modifier la configuration réseau ».
- Guide : étape « Réseau » de l'installation (valeurs à saisir, exemples Freebox et routeur TP-Link).

#### Version 1.0.3
- Liste des serveurs FiveM : le titre affiché (sv_projectName) et la description (sv_projectDesc) remplaçaient le nom du serveur par celui de la recette ESX/QBCore. Ils suivent maintenant le nom choisi dans le panneau, sauf s'ils ont été personnalisés.
- Guide : dépannage « délai dépassé » en ligne (redirections de ports Freebox + routeur TP-Link, NAT loopback, IPv4 fullstack).

#### Version 1.0.2
- Panneau web sur un port propre à chaque projet : 7090/TCP (au lieu de 8092). La mise à jour d'une installation existante (`sudo sh install.sh`) applique le nouveau port automatiquement.

#### Version 1.0.1
- Clavier : la disposition est demandée pendant l'installation de l'ISO, avec Français (AZERTY) présélectionné ; elle est appliquée au système installé (paquets console-setup et keyboard-configuration) et l'assistant du premier démarrage l'affiche, permet de la tester et de la changer avant la saisie des mots de passe.

#### Version 1.0.0
- Première version : ISO Debian 13 (écrans de l'installeur : base RP ESX Legacy ou QBCore, nombre de joueurs avec 15 par défaut, calcul de la RAM), assistant du premier démarrage (MariaDB, FXServer + txAdmin, panneau), panneau web MCIE (assistant txAdmin avec code PIN, server.cfg en français, ressources, base de données et sauvegardes, mise à jour de FXServer, journaux, calculateur de RAM), guide Markdown, HTML et PDF.
- Dépôt organisé comme MCIE Mail et MCIE Server (`telechargements/`, `publier/`, workflow `iso.yml`).

</details>


## Le dépôt

| Dossier | Contenu |
|---|---|
| `mcie-dedicated-server-vol-1/` | l'application (`install.sh`, portail, serveurs) |
| `iso/` | construction de l'ISO : `bash iso/construire-iso.sh debian-13.X.0-amd64-netinst.iso` |
| `docs/` | le guide complet ([GUIDE-MCIE-DEDICATED-SERVER-VOL-1.md](docs/GUIDE-MCIE-DEDICATED-SERVER-VOL-1.md)) et le texte de la Release |
| `publier/` | publication sur GitHub depuis Windows ou Linux ([mode d'emploi](publier/LISEZ-MOI.md)) |
| `scripts/`, `.github/` | fabrication automatique de la Release (documentation, zips, ISO) à chaque étiquette `v*` |

Historique : [CHANGELOG.md](CHANGELOG.md) · Licence : [LICENSE](LICENSE) · Problèmes : [Issues](https://github.com/mcie-project/mcie-dedicated-server-vol-1/issues)
