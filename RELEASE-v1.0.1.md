## MCIE Dedicated Server Volume 1 1.0.1 pour Debian 13

Trois serveurs de jeu dédiés indépendants sur une seule machine : **ARK: Survival Evolved**, **7 Days to Die** et **GTA RP (FiveM)**, avec **20 joueurs par serveur** par défaut. Le **portail d'administration** est sur le **port 6090** : chaque serveur s'y démarre et s'y arrête séparément.

**Nouveau en 1.0.1** : les noms et nombres de joueurs choisis dans les panneaux sont toujours appliqués (ARK 1.0.5, 7 Days to Die 1.0.5, GTA RP 1.0.3) ; ARK n'apparaît plus en double dans la liste LAN ; le portail (6090) affiche un diagnostic réseau (adresse locale, adresse publique, ports ouverts) ; nouvelle section de dépannage « délai dépassé » (Freebox + routeur TP-Link, NAT loopback). La version 1.0.0 reste disponible dans les Releases.

| Fichier | Contenu |
|---|---|
| 💿 `mcie-dedicated-server-vol-1-1.0.1-debian13-amd64.iso` | **ISO d'installation** : Debian 13 et la solution. Choix des serveurs, joueurs et calcul de la configuration pour les faire tourner en même temps ; assistant du premier démarrage ; portail et panneaux. |
| `mcie-dedicated-server-vol-1-1.0.1-debian13-amd64.iso.sha256` | somme de contrôle de l'ISO |
| 📦 `mcie-dedicated-server-vol-1-1.0.1-debian13.zip` | la solution pour une Debian 13 existante : `sudo sh install.sh` |
| 📘 `mcie-dedicated-server-vol-1-1.0.1-debian13-documentation-pdf-html.zip` | le guide d'installation et d'utilisation et les guides des trois serveurs (Markdown, HTML, PDF) |
| 🧰 `mcie-dedicated-server-vol-1-iso-kit-1.0.1-debian13.zip` | le kit pour construire l'ISO soi-même |
| `SHA256SUMS` | sommes de contrôle des zips |

**Configuration pour 20 joueurs sur chaque serveur, les trois en même temps :** 19,5 Go de RAM minimum, **32 Go conseillés**, 8 cœurs minimum (10 conseillés), 120 Go de disque minimum (200 Go SSD conseillés). Les valeurs pour un ou deux serveurs sont dans le guide, section 2.

**Ports :**
- administration : 6090 (portail), 9090 (ARK), 8090 (7 Days to Die) et 7090 (GTA RP), sur le réseau local uniquement ;
- jeux, à rediriger sur la box : ARK 7777/UDP, 7778/UDP et 27015/UDP ; 7 Days to Die 26900/TCP+UDP et 26901-26903/UDP ; GTA RP 30120/TCP+UDP.

**Installation :** copiez l'ISO sur une clé USB (Rufus en mode DD ou `dd`), démarrez dessus et suivez les écrans. Le clavier français AZERTY est présélectionné. Ouvrez ensuite le portail `http://IP:6090`.
