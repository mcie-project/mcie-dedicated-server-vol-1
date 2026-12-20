<p align="center"><img src="artwork/wallpaper-1920x1080.png" alt="MCIE Dedicated Server Volume 1" width="100%"></p>

# MCIE Dedicated Server Volume 1 1.0.3 pour Debian 13

Trois serveurs de jeu dédiés **indépendants** sur une seule machine **Debian 13** « trixie » : **ARK: Survival Evolved**, **7 Days to Die** et **GTA RP** (FiveM). **20 joueurs par serveur** par défaut. Le **portail d'administration** est sur le **port 6090** : chaque serveur s'y démarre et s'y arrête séparément. L'ISO d'installation calcule la configuration nécessaire pour faire tourner les serveurs en même temps. **Nouveau en 1.0.3** : correction du « délai dépassé » à la connexion aux trois jeux : chaque serveur attend que le réseau soit prêt avant de démarrer, steamclient.so est réparé (ARK, 7 Days to Die), chaque panneau affiche une zone « Connexion des joueurs » et des commandes de diagnostic existent (`sudo mcie-diagnostic-ark`, `-7d2d`, `-gtarp`) ; serveurs ARK 1.0.7, 7 Days to Die 1.0.7 et GTA RP 1.0.5. **En 1.0.2** : installation de l'ISO avec configuration réseau manuelle obligatoire (adresse IP fixe, masque, passerelle, DNS ; plus de DHCP), vérifiée et modifiable au premier démarrage ; serveurs ARK 1.0.6, 7 Days to Die 1.0.6 et GTA RP 1.0.4. **En 1.0.1** : les noms et nombres de joueurs choisis dans les panneaux sont toujours appliqués (ARK 1.0.5, 7 Days to Die 1.0.5, GTA RP 1.0.3) ; ARK n'apparaît plus en double dans la liste LAN ; le portail (6090) affiche un diagnostic réseau (adresse locale, adresse publique, ports ouverts) ; nouvelle section de dépannage « délai dépassé » (Freebox + routeur TP-Link, NAT loopback). Projet communautaire — Serge Martins · Martins & Cie · inframcie.fr

Dépôt : https://github.com/mcie-project/mcie-dedicated-server-vol-1 · ISO : [Releases](https://github.com/mcie-project/mcie-dedicated-server-vol-1/releases) · Problèmes : [Issues](https://github.com/mcie-project/mcie-dedicated-server-vol-1/issues) · compte GitHub mcie-project

## Sommaire
1. [Les serveurs de la solution](#1-les-serveurs-de-la-solution)
2. [Configuration requise : 20 joueurs par serveur](#2-configuration-requise--20-joueurs-par-serveur)
3. [Démarrage rapide](#3-démarrage-rapide)
4. [Créer l'ISO](#4-créer-liso)
5. [Documentation](#5-documentation)
6. [Téléchargements](#6-téléchargements)
7. [Publier sur GitHub](#7-publier-sur-github)
8. [Arborescence du dépôt](#8-arborescence-du-dépôt)
9. [Ports et sécurité](#9-ports-et-sécurité)
10. [Contribuer, licence](#10-contribuer-licence)

## 1. Les serveurs de la solution

| Serveur | Jeu | Administration | Joueurs (défaut) | Joueurs sur |
|---|---|---|---|---|
| **Portail MCIE Dedicated Server** | les trois serveurs : état, mémoire, démarrage, arrêt, démarrage automatique, calculateur, ports | **http://IP:6090** | — | — |
| MCIE ARK Server Manager | serveur dédié ARK: Survival Evolved | http://IP:9090 | 20 | PC Steam et Epic |
| MCIE 7D2D Manager | serveur dédié 7 Days to Die | http://IP:8090 | 20 | PC Steam (PS5/Xbox Series en cross-play, 8 max.) |
| MCIE GTA RP Manager | serveur GTA RP FiveM (txAdmin, MariaDB, ESX Legacy ou QBCore) | http://IP:7090 | 20 | PC avec GTA V + FiveM |

Chaque serveur est **indépendant** : vous pouvez en installer un, deux ou les trois, en ajouter un plus tard, et les faire tourner ensemble ou l'un après l'autre.

## 2. Configuration requise : 20 joueurs par serveur

| Serveurs qui tournent **en même temps** | RAM minimum | RAM conseillée | Processeur | Disque |
|---|---|---|---|---|
| ARK seul | 7,5 Go | 12 Go | 2 cœurs (4 conseillés) | 40 Go (60 Go SSD) |
| 7 Days to Die seul | 9 Go | 16 Go | 4 cœurs (6 conseillés) | 60 Go (100 Go SSD) |
| GTA RP seul | 5 Go | 12 Go | 2 cœurs (4 conseillés) | 40 Go (60 Go SSD) |
| ARK + GTA RP | 11,5 Go | 24 Go | 4 cœurs (6 conseillés) | 70 Go (110 Go SSD) |
| 7 Days to Die + GTA RP | 13 Go | 24 Go | 6 cœurs (8 conseillés) | 90 Go (150 Go SSD) |
| ARK + 7 Days to Die | 15,5 Go | 32 Go | 6 cœurs (8 conseillés) | 90 Go (150 Go SSD) |
| **Les trois (60 joueurs)** | **19,5 Go** | **32 Go** | **8 cœurs (10 conseillés)** | **120 Go (200 Go SSD)** |

Détail du calcul, formules et exemple de machine : [guide, section 2](docs/GUIDE-MCIE-DEDICATED-SERVER-VOL-1.md#2-configuration-requise). Ce calcul est aussi fait pendant l'installation de l'ISO, au premier démarrage et dans le portail. Un serveur arrêté ne consomme pas de mémoire.

## 3. Démarrage rapide

**Avec l'ISO (recommandé) :** téléchargez l'ISO dans les [Releases](https://github.com/mcie-project/mcie-dedicated-server-vol-1/releases), copiez-la sur une clé USB (Rufus en mode DD, balenaEtcher, Ventoy ou `dd`) et démarrez dessus. Cochez les serveurs à installer et suivez les écrans. Ouvrez ensuite le portail `http://IP:6090`.

**Sur un Debian 13 existant :**
```
unzip mcie-dedicated-server-vol-1-1.0.3-debian13.zip && cd mcie-dedicated-server-vol-1-1.0.3 && sudo sh install.sh --servers ark,7d2d,gtarp --start
```
Pour ajouter un serveur plus tard : `sudo sh /opt/mcie-ds-installer/install.sh --servers gtarp`. Relancer `install.sh` met à jour une installation existante.

## 4. Créer l'ISO

```
sudo apt-get install xorriso cpio gzip curl
bash iso/construire-iso.sh debian-13.X.0-amd64-netinst.iso
# → dist/mcie-dedicated-server-vol-1-1.0.3-debian13-amd64.iso + .sha256 (démarrage BIOS et UEFI)
```
Kit sans cloner le dépôt : `telechargements/mcie-dedicated-server-vol-1-iso-kit-1.0.3-debian13.zip`. **GitHub Actions** : *Actions › ISO › Run workflow*, ou une étiquette `v*` : l'ISO est jointe à la Release ([iso/ISO-RELEASES.md](iso/ISO-RELEASES.md)).

## 5. Documentation

| Document | Markdown | HTML | PDF |
|---|---|---|---|
| **Guide d'installation et d'utilisation de MCIE Dedicated Server Volume 1** (les 3 serveurs, configuration pour 20 joueurs chacun et en même temps, portail 6090, ports, dépannage) | [MD](docs/GUIDE-MCIE-DEDICATED-SERVER-VOL-1.md) | [HTML](docs/html/GUIDE-MCIE-DEDICATED-SERVER-VOL-1.html) | [PDF](docs/pdf/GUIDE-MCIE-DEDICATED-SERVER-VOL-1.pdf) |
| Guide du serveur ARK: Survival Evolved | [MD](docs/serveurs/GUIDE-MCIE-ARK.md) | [HTML](docs/serveurs/html/GUIDE-MCIE-ARK.html) | [PDF](docs/serveurs/pdf/GUIDE-MCIE-ARK.pdf) |
| Guide du serveur 7 Days to Die | [MD](docs/serveurs/GUIDE-MCIE-7D2D.md) | [HTML](docs/serveurs/html/GUIDE-MCIE-7D2D.html) | [PDF](docs/serveurs/pdf/GUIDE-MCIE-7D2D.pdf) |
| Guide du serveur GTA RP | [MD](docs/serveurs/GUIDE-MCIE-GTARP.md) | [HTML](docs/serveurs/html/GUIDE-MCIE-GTARP.html) | [PDF](docs/serveurs/pdf/GUIDE-MCIE-GTARP.pdf) |
| Présentation du projet | [PROJET.md](PROJET.md) | | |

## 6. Téléchargements

| Fichier (`telechargements/`, aussi joint à chaque Release) | Contenu |
|---|---|
| `mcie-dedicated-server-vol-1-1.0.3-debian13.zip` | la solution pour une Debian 13 existante (`sudo sh install.sh`) |
| `mcie-dedicated-server-vol-1-1.0.3-debian13-documentation-pdf-html.zip` | le guide et les guides des trois serveurs (Markdown, HTML, PDF) |
| `mcie-dedicated-server-vol-1-iso-kit-1.0.3-debian13.zip` | le kit pour construire l'ISO |
| `SHA256SUMS` | sommes de contrôle |

## 7. Publier sur GitHub

Comme pour MCIE Mail et MCIE Server, avec Git seulement ([PUBLIER.md](PUBLIER.md)) :
- **Windows** : placez `MCIE-Dedicated-Server-Vol-1-1.0.3-Debian13-depot-github-final.zip` à côté de `publier/publier-github.bat` et double-cliquez sur le `.bat`.
- **Linux** : `sh publier/publier-github.sh MCIE-Dedicated-Server-Vol-1-1.0.3-Debian13-depot-github-final.zip`.

Chaque version s'ajoute aux précédentes, sans les remplacer. Son étiquette lance la construction de l'ISO et crée la Release.

## 8. Arborescence du dépôt

```
mcie-dedicated-server-vol-1/
  install.sh                 installation commune (choix des serveurs, configuration, portail)
  portail/                   portail d'administration (port 6090)
  serveurs/mcie-ark-server-manager/   ARK: Survival Evolved (install.sh + panneau 9090)
  serveurs/mcie-7d2d-manager/         7 Days to Die (install.sh + panneau 8090)
  serveurs/mcie-gtarp-manager/        GTA RP FiveM (install.sh + panneau 7090)
iso/                         construction de l'ISO, préconfiguration, écrans, premier démarrage
docs/                        guide de la solution ; docs/serveurs/ : guides des trois serveurs
telechargements/             zips prêts à installer, kit ISO, SHA256SUMS
publier/                     publication sur GitHub (Windows : .bat, Linux : .sh)
artwork/                     illustrations (triptyque des trois serveurs)
scripts/                     illustration, documentation, téléchargements
.github/workflows/iso.yml    ISO + Release à chaque étiquette v*
```

## 9. Ports et sécurité

| Serveur | À rediriger sur la box | Réseau local uniquement |
|---|---|---|
| ARK: Survival Evolved | 7777/UDP, 7778/UDP, 27015/UDP | 9090 (panneau), 27020 (RCON) |
| 7 Days to Die | 26900/TCP+UDP, 26901-26903/UDP | 8090 (panneau), 8081 (telnet), 8080 |
| GTA RP | 30120/TCP+UDP | 7090 (panneau), 40120 (txAdmin), 3306 (MariaDB) |
| Portail | — | **6090** |

Chaque jeu tourne sous son propre compte système (`ark`, `sdtd`, `fivem`). Le portail tourne sous `mcie-portail` et peut seulement démarrer, arrêter, redémarrer et activer ou désactiver au démarrage les trois services de jeu (règle sudo limitée). Les mots de passe sont hachés (PBKDF2) et les formulaires sont protégés contre le CSRF.

## 10. Contribuer, licence

Voir [CONTRIBUTING.md](CONTRIBUTING.md). Licence MIT. ARK: Survival Evolved (Studio Wildcard), 7 Days to Die (The Fun Pimps), GTA V (Rockstar Games) et FiveM (Cfx.re) sont des marques de leurs propriétaires. Ce projet n'est ni affilié à ces sociétés ni approuvé par elles. Les serveurs sont téléchargés depuis leurs sources officielles. Les illustrations sont des créations originales, sans logo de jeu.
