# MCIE GTA RP Manager 2.0.0 — l'application

Installation ou mise à jour sur une Debian 13 existante :
```
sudo sh install.sh                                                   # panneau seul
sudo sh install.sh --with-server --players 15 --framework esx --start   # + MariaDB + FXServer/txAdmin
```
Options : `--framework qbcore`, `--license cfxk_…` (préremplit la clé dans txAdmin), `--players N`.
Panneau web : `http://IP:7090` (utilisateur `admin`), puis onglet **Démarrage** pour l'assistant txAdmin.
Guide complet : `GUIDE-MCIE-GTARP.md` (et `GUIDE-MCIE-GTARP.pdf`).
