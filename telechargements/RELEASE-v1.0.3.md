# MCIE Dedicated Server Volume 1 1.0.3 pour Debian 13

Mise à jour corrective : **« délai dépassé » à la connexion des joueurs**, en local comme depuis Internet.

## Nouveautés

- Serveurs mis à jour : MCIE ARK Server Manager 1.0.7, MCIE 7D2D Manager 1.0.7, MCIE GTA RP Manager 1.0.5.
- Correction du « délai dépassé » à la connexion aux trois jeux : chaque serveur attend que le réseau soit prêt avant de démarrer ; steamclient.so vérifié et réparé (ARK, 7 Days to Die) ; carte réseau à adresse fixe en « auto » ; ports ouverts si un pare-feu est actif.
- Chaque panneau affiche une zone « Connexion des joueurs » ; diagnostic en console : `sudo mcie-diagnostic-ark`, `sudo mcie-diagnostic-7d2d`, `sudo mcie-diagnostic-gtarp`.
- Assistant du premier démarrage : la configuration réseau saisie utilise « auto ».

## Mettre à jour une installation existante

Sur le serveur, depuis le dossier de la nouvelle version :

```
sudo sh install.sh
```

La configuration, les mots de passe et les sauvegardes sont conservés. Redémarrez ensuite la machine (ou les serveurs de jeu), puis regardez la zone « Connexion des joueurs » du tableau de bord.
