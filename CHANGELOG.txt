# Historique des versions

## 1.0.3
- Serveurs mis à jour : MCIE ARK Server Manager 1.0.7, MCIE 7D2D Manager 1.0.7, MCIE GTA RP Manager 1.0.5.
- Correction du « délai dépassé » à la connexion aux trois jeux : chaque serveur attend que le réseau soit prêt avant de démarrer ; steamclient.so vérifié et réparé (ARK, 7 Days to Die) ; carte réseau à adresse fixe en « auto » ; ports ouverts si un pare-feu est actif.
- Chaque panneau affiche une zone « Connexion des joueurs » ; diagnostic en console : `sudo mcie-diagnostic-ark`, `sudo mcie-diagnostic-7d2d`, `sudo mcie-diagnostic-gtarp`.
- Assistant du premier démarrage : la configuration réseau saisie utilise « auto ».

## 1.0.2
- ISO : configuration réseau manuelle obligatoire pendant l'installation (adresse IP fixe, masque, passerelle, DNS ; DHCP désactivé).
- Premier démarrage : affichage et modification de la configuration réseau ; sans Internet, choix « Modifier la configuration réseau ».
- Serveurs mis à jour : MCIE ARK Server Manager 1.0.6, MCIE 7D2D Manager 1.0.6, MCIE GTA RP Manager 1.0.4.
- Guide : étape « Réseau » de l'installation et du premier démarrage.

## 1.0.1
- Serveurs mis à jour : MCIE ARK Server Manager 1.0.5, MCIE 7D2D Manager 1.0.5, MCIE GTA RP Manager 1.0.3.
- ARK : nom du serveur et nombre de joueurs passés sur la ligne de commande et réappliqués avant chaque démarrage (ARK réécrit ses fichiers en s'arrêtant) ; adresse d'écoute fixée (plus de doublon dans la liste LAN).
- 7 Days to Die : serverconfig.xml vérifié et recopié avant chaque démarrage.
- GTA RP : le titre de la liste FiveM (sv_projectName) suit le nom du serveur au lieu du nom de la recette.
- Portail : diagnostic réseau (adresse locale, adresse publique, ports du jeu à l'écoute).
- Guide : dépannage « délai dépassé » en ligne.

## 1.0.0
- Première version de MCIE Dedicated Server Volume 1 : réunit MCIE ARK Server Manager 1.0.4, MCIE 7D2D Manager 1.0.4 et MCIE GTA RP Manager 1.0.2 sur une même machine Debian 13.
- Portail d'administration commun (port 6090) : état et mémoire de chaque serveur ; démarrage, arrêt, redémarrage et démarrage automatique de chaque serveur séparément ; calculateur de configuration pour plusieurs serveurs en même temps ; ports.
- ISO Debian 13 : choix des serveurs, 20 joueurs par serveur par défaut, configuration nécessaire pour les faire tourner en même temps, clavier AZERTY français présélectionné ; assistant du premier démarrage.
- Installation commune `install.sh` : ajout d'un serveur plus tard (`--servers`), mise à jour (`--panels-only`).
- Guide d'installation et d'utilisation (Markdown, HTML, PDF) avec la configuration minimum pour 20 joueurs par serveur, seul, à deux ou à trois ; guides des trois serveurs.
