# MCIE Dedicated Server Volume 1 2.0.1 — la solution

Installation ou mise à jour sur une Debian 13 existante :
```
sudo sh install.sh                                     # questions : serveurs à installer, mot de passe
sudo sh install.sh --servers ark,7d2d,gtarp --start    # les trois serveurs, 20 joueurs chacun
sudo sh install.sh --servers gtarp                     # ajouter un serveur plus tard
sudo sh install.sh --panels-only                       # mettre à jour les panneaux et le portail
```
Administration : `http://IP:6090` (utilisateur `admin`). Panneaux : ARK 9090, 7 Days to Die 8090, GTA RP 7090.
Options : `sudo sh install.sh --help`. Guide complet : `GUIDE-MCIE-DEDICATED-SERVER-VOL-1.md` et `GUIDE-MCIE-DEDICATED-SERVER-VOL-1.pdf` ; guides des serveurs : `guides-des-serveurs/`.
