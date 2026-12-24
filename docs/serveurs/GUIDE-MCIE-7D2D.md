# Guide MCIE 7D2D Manager

Ce guide explique comment monter un serveur dédié **7 Days to Die** sous **Debian 13**. Le serveur se pilote ensuite depuis un navigateur.

![MCIE 7D2D Manager](../artwork/wallpaper-1920x1080.png)

---

## 1. Ce que contient la solution

| Élément | Rôle |
|---|---|
| **ISO MCIE 7D2D Manager** | Installe Debian 13 déjà préparé (français, fuseau horaire ; clavier au choix, AZERTY français par défaut). Avant le partitionnement, elle affiche les besoins matériels, demande le cross-play, le nombre de joueurs et le monde, puis calcule la RAM nécessaire. |
| **Assistant du premier démarrage** | Il vérifie la RAM et peut créer un fichier d'échange (swap). Il installe ensuite SteamCMD, télécharge le serveur 7 Days to Die et configure le panneau. |
| **Panneau web** (port 8090) | Permet de régler tout le `serverconfig.xml` en français. Il vérifie le cross-play, gère les mods (installation d'un `.zip`, activation, suppression) et donne accès à la console telnet et aux journaux. Il démarre, arrête et met à jour le serveur, avec le choix de la branche Steam. |
| **install.sh** | Installe la même chose sur une Debian 13 déjà en place. Relancé, il met à jour une installation existante. |

---

## 2. Configuration requise

| | Minimum | Conseillé |
|---|---|---|
| **Processeur** | 64 bits, 4 cœurs | 6 cœurs ou plus à fréquence élevée. La lune de sang sollicite surtout la vitesse d'un cœur. |
| **Mémoire (RAM)** | voir le calcul ci-dessous | voir le calcul ci-dessous |
| **Disque** | 60 Go | 100 Go ou plus, **SSD NVMe**. Les sauvegardes grossissent avec le temps de jeu. |
| **Réseau** | Connexion Internet pour télécharger le jeu | Fibre, avec un bon débit montant |

### Combien de RAM par joueur ?

Les développeurs ne publient pas de formule officielle. MCIE 7D2D Manager utilise un calcul volontairement prudent, recoupé avec les relevés des hébergeurs :

1. **Le monde chargé** : environ **4 Go** pour Navezgane ou un monde aléatoire 6K, **5 Go** pour 8K, **6 Go** pour 10K.
2. **Chaque joueur connecté** ajoute **200 à 400 Mo**. Il charge sa propre zone de la carte et, pendant la lune de sang, ses propres zombies (8 par joueur par défaut).
3. **Chaque mod** ajoute de 250 Mo (petit mod) à plusieurs Go (mod complet comme Darkness Falls).
4. **Debian 13 et le panneau** utilisent environ **1 Go**.
5. Une **marge de 25 %** s'ajoute à la valeur conseillée, qui ne descend jamais sous **8 Go**. La mémoire augmente avec la durée de la partie et pendant la lune de sang.

> **Formules utilisées partout (installeur, assistant, panneau) :**
> minimum = monde + joueurs × 0,2 Go + 1 Go
> conseillé = (monde + joueurs × 0,4 Go + 1 Go) × 1,25, avec 8 Go au minimum

### Exemple : 8 joueurs sur un monde aléatoire 8K

| Poste | RAM |
|---|---|
| Monde 8K | 5 Go |
| 8 joueurs × 200 à 400 Mo | 1,6 à 3,2 Go |
| Debian 13 | 1 Go |
| **Minimum pour lancer le jeu** | **7,6 Go** |
| **Conseillé** (+25 %) | **11,5 Go, soit 12 Go de RAM** |

Pour **30 joueurs sur un monde 8K**, il faut 12 Go au minimum et **24 Go** sont conseillés.

### Tableau récapitulatif (sans mod) : minimum / RAM conseillée

| Joueurs | Navezgane ou 6K | Monde 8K | Monde 10K |
|---|---|---|---|
| 2 | 5,4 / **8 Go** | 6,4 / **12 Go** | 7,4 / **12 Go** |
| 4 | 5,8 / **12 Go** | 6,8 / **12 Go** | 7,8 / **12 Go** |
| **8** | 6,6 / **12 Go** | **7,6 / 12 Go** | 8,6 / **16 Go** |
| 16 | 8,2 / **16 Go** | 9,2 / **16 Go** | 10,2 / **24 Go** |
| 24 | 9,8 / **24 Go** | 10,8 / **24 Go** | 11,8 / **24 Go** |
| 32 | 11,4 / **24 Go** | 12,4 / **24 Go** | 13,4 / **32 Go** |
| 50 | 15 / **32 Go** | 16 / **48 Go** | 17 / **48 Go** |

Le **calculateur** du tableau de bord refait ce calcul avec votre monde, vos joueurs et vos mods. Il le compare aussi à la RAM réelle de la machine.

---

## 3. Plateformes et cross-play

| Plateforme | Peut rejoindre ce serveur ? |
|---|---|
| PC **Steam** | ✅ Oui, toujours |
| **PlayStation 5** | ✅ Oui, si le cross-play est activé et que toutes les conditions ci-dessous sont remplies |
| **Xbox Series X\|S** | ✅ Oui, aux mêmes conditions |
| PS4 / Xbox One | ❌ Non (anciennes versions du jeu, sans cross-play) |
| Nintendo Switch | ❌ Non (le jeu n'existe pas sur Switch) |

**Conditions du cross-play consoles.** L'onglet **Cross-play** du panneau les vérifie une par une et peut les appliquer en un clic :

- `ServerAllowCrossplay` = true, `EACEnabled` = true, `IgnoreEOSSanctions` = false
- **8 joueurs maximum**
- **aucun mod**
- monde de **8K maximum**
- réglages dans les limites autorisées : XP 25 à 300 %, dégâts des joueurs aux blocs 25 à 300 %, dégâts des zombies aux blocs (normaux et lune de sang) 25 % minimum, durée du jour 10 minutes minimum, zombies de la lune de sang 4 à 64 par joueur, butin 200 % maximum, réapparition du butin 5 jours minimum, largages toutes les 24 heures minimum

Si une seule condition manque, les joueurs PC entrent quand même, mais **les consoles ne voient pas le serveur**. Tous les joueurs doivent aussi avoir la même version du jeu que le serveur.

---

## 4. Créer la clé USB

1. Récupérez `mcie-7d2d-manager-2.0.0-debian13-amd64.iso`. Il se trouve dans la page **Releases** du dépôt GitHub, ou vous pouvez le construire vous-même (section 9).
2. Copiez-le sur une clé USB de 2 Go ou plus. **Le contenu de la clé sera effacé.**
   - Sous Windows : [Rufus](https://rufus.ie) (mode **DD** si demandé) ou balenaEtcher.
   - Sous Linux : `sudo dd if=mcie-7d2d-manager-2.0.0-debian13-amd64.iso of=/dev/sdX bs=4M status=progress oflag=sync`
3. Démarrez le serveur sur la clé (F12, F11, F8 ou Échap selon la carte mère). L'ISO démarre en BIOS comme en UEFI.

## 5. Installation pas à pas

1. **Menu de démarrage** : choisissez « Installer MCIE 7D2D Manager (graphique) ».
2. Langue et fuseau horaire sont préréglés en français. Clavier : pendant l'installation, la disposition du clavier est demandée avec **Français (AZERTY)** déjà sélectionné : appuyez sur Entrée pour garder l'AZERTY, ou choisissez la disposition du clavier de votre ordinateur (Belge, Suisse romande, Canadien français, QWERTY…). Ce choix est appliqué au système installé, et l'assistant du premier démarrage le vérifie avant de demander les mots de passe (test et changement possibles). Le nom de machine proposé est `mcie-7d2d`.
3. **Réseau : configuration manuelle (obligatoire).** L'installeur ne prend pas d'adresse automatique (DHCP) : il vous demande, l'un après l'autre, l'**adresse IP fixe** du serveur (par exemple `192.168.0.20`), le **masque** (`255.255.255.0` pour un réseau en 192.168.0.x), la **passerelle** (l'adresse de votre box ou de votre routeur, par exemple `192.168.0.254` pour un routeur TP-Link, `192.168.1.254` pour une Freebox seule) et le ou les **serveurs DNS** (l'adresse de la box, ou `1.1.1.1`). Choisissez une adresse **libre et hors de la plage DHCP** du routeur. Un serveur de jeu doit toujours garder la même adresse, sinon les redirections de ports cessent de fonctionner. Si une valeur est fausse, l'installeur ne pourra pas télécharger les paquets : revenez en arrière et corrigez-la. Au premier démarrage, l'assistant affiche la configuration réseau et permet de la **modifier**.
4. **Mots de passe** : l'installeur demande le mot de passe `root` puis crée votre compte utilisateur.
5. **Écrans MCIE**, avant le partitionnement :
   - **Bienvenue** : configuration matérielle et plateformes compatibles.
   - **Cross-play** : accueillir ou non les joueurs PS5 et Xbox Series.
   - **Nombre de joueurs** : de 2 à 50. Avec le cross-play, il est ramené à 8 si besoin.
   - **Monde** : Navezgane (carte fixe) ou monde aléatoire 6K, 8K ou 10K. Avec le cross-play, 8K au maximum.
   - **Configuration nécessaire** : détail du calcul de RAM, minimum, valeur conseillée, RAM de votre machine, puis verdict (*OK*, *ATTENTION* ou *INSUFFISANT*).
   - Si la RAM est insuffisante, vous pouvez revenir aux choix ou continuer quand même.
6. **Partitionnement** : choisissez le disque. « Assisté – utiliser un disque entier » convient. **Le disque est effacé.**
7. Debian s'installe : système minimal et serveur SSH, sans bureau. Les dépôts `contrib` et `non-free` sont activés pour SteamCMD.
8. Retirez la clé et redémarrez.

## 6. Premier démarrage

L'assistant s'ouvre tout seul sur l'écran de la machine :

1. Il vérifie la connexion Internet.
2. Il fait confirmer le cross-play, les joueurs et le monde, et recalcule la RAM.
3. Il propose un **fichier d'échange (swap)** de 4 à 16 Go si la RAM est juste.
4. Il demande le **mot de passe du panneau web** (utilisateur `admin`).
5. Il **installe SteamCMD et télécharge 7 Days to Die**.
6. Il affiche un **résumé** : adresse du panneau, mot de passe telnet et ports à ouvrir.

Le serveur démarre ensuite. Le premier lancement prend 2 à 10 minutes, plus si un monde aléatoire doit être généré. Le serveur redémarre aussi avec la machine.

---

## 7. Le panneau web

Ouvrez `http://<adresse-du-serveur>:8090` et connectez-vous avec l'utilisateur `admin`.

| Onglet | Contenu |
|---|---|
| **Tableau de bord** | État du serveur, boutons Démarrer, Redémarrer et Arrêter (avec sauvegarde du monde avant l'arrêt). Utilisation de la RAM (dont celle du jeu), du disque et du processeur. Mise à jour du jeu et calculateur de RAM. |
| **Général** | Nom, description, message de connexion, joueurs, places réservées et admin, mot de passe, visibilité, région, langue. |
| **Monde** | Navezgane, monde aléatoire ou monde déjà généré. Graine, taille, nom de la partie, distance d'affichage, durée du jour, biomes, tempêtes, performances. |
| **Difficulté & zombies** | Difficulté, XP, dégâts aux blocs, vitesse des zombies (jour, nuit, féroces, lune de sang), nombre de zombies et d'animaux, lune de sang, butin, largages. Préréglages XP et butin. |
| **Joueurs & PvP** | Pénalité de mort, objets perdus, sac de couchage, mode PvP, partage d'XP, zone protégée des débutants. |
| **Bases** | Blocs de revendication : nombre, taille, solidité, expiration. |
| **Réseau & admin** | Ports, EasyAntiCheat, cross-play, telnet, tableau de bord intégré au jeu. |
| **Cross-play** | Vérification de chaque condition, puis bouton « Appliquer les réglages cross-play ». |
| **Mods** | Installation d'un mod depuis un `.zip`, activation, désactivation et suppression. |
| **Lancement** | Branche Steam (stable ou expérimentale) et paramètres de démarrage. |
| **Fichier XML** | Édition directe de `serverconfig.xml`. Une copie de sécurité est faite avant chaque enregistrement (40 conservées) et vous pouvez la restaurer. |
| **Console** | Sauvegarder, lister les joueurs, voir l'heure de jeu et la mémoire, envoyer un message, ajouter un admin, expulser, bannir, ou saisir une commande libre. |
| **Journaux** | Journal du jeu, du service et des mises à jour. |

**Bon à savoir**
- Le panneau ne touche qu'aux propriétés modifiées. Les commentaires et les propriétés inconnues du fichier sont conservés. Un point rouge signale un réglage présent dans le fichier.
- Les changements s'appliquent au redémarrage : utilisez **« Enregistrer et redémarrer »**. Le panneau sauvegarde alors le monde, arrête proprement, écrit le fichier puis relance.
- Le panneau fonctionne aussi **hors ligne**. Ouvrez `panel/index.html` dans un navigateur, cliquez sur **Importer** pour charger un `serverconfig.xml`, modifiez-le, puis cliquez sur **Exporter**.

---

## 8. Réseau : ports à ouvrir

| Port | Protocole | Rôle | À rediriger sur la box ? |
|---|---|---|---|
| 26900 | TCP et UDP | Jeu | ✅ Oui |
| 26901 à 26903 | UDP | Jeu | ✅ Oui |
| 8081 | TCP | Console telnet | ❌ Non |
| 8080 | TCP | Tableau de bord intégré au jeu | ❌ Non (sauf derrière un proxy) |
| 8090 | TCP | Panneau MCIE | ❌ Non, réseau local ou VPN uniquement |

Donnez une **adresse IP fixe** au serveur (bail DHCP réservé). Si un routeur se trouve derrière la box (double NAT), redirigez les ports sur la box **et** sur le routeur.

---

## 9. Installer sans l'ISO / construire l'ISO

**Sur une Debian 13 existante** (fichier `mcie-7d2d-manager-2.0.0-debian13.zip` de la Release) :
```bash
unzip mcie-7d2d-manager-2.0.0-debian13.zip && cd mcie-7d2d-manager-2.0.0
sudo sh install.sh --with-game --players 8 --world RWG:8192 --crossplay --start
```
Relancer `sudo sh install.sh` plus tard **met à jour** le panneau. La configuration, les mots de passe et les sauvegardes sont conservés.

**Construire l'ISO** (sur Debian, Ubuntu ou WSL) :
```bash
sudo apt-get install xorriso cpio gzip curl
bash iso/construire-iso.sh debian-13.X.0-amd64-netinst.iso   # ou sans argument : téléchargement automatique
```
L'ISO est créée dans `dist/`, avec son `.sha256` et un journal. GitHub la construit aussi à chaque étiquette `v*` et la joint à la Release.

**Publier sur GitHub** : comme pour MCIE Mail et MCIE Server, avec `publier/publier-github.bat` (Windows) ou `publier/publier-github.sh` (Linux). Mode d'emploi : `publier/LISEZ-MOI.md`.

## 10. Emplacements et commandes utiles

| Quoi | Où |
|---|---|
| Jeu | `/home/sdtd/server` |
| Configuration du jeu | `/home/sdtd/serverconfig.xml` (en dehors du dossier du jeu, pour ne pas être écrasée par les mises à jour) |
| Sauvegardes des parties | `/home/sdtd/.local/share/7DaysToDie/Saves` |
| Mondes générés | `/home/sdtd/.local/share/7DaysToDie/GeneratedWorlds` |
| Mods | `/home/sdtd/server/Mods` (désactivés : `Mods-disabled`) |
| Journal du jeu | `/home/sdtd/logs/output_log.txt` |
| Panneau | `/opt/mcie-7d2d-manager`, `/etc/mcie-7d2d`, `/var/lib/mcie-7d2d` |

```bash
sudo systemctl status 7dtd-server          # état du serveur
sudo systemctl status mcie-7d2d-panel      # état du panneau
sudo journalctl -u 7dtd-server -f          # journal du service en direct
sudo -u sdtd MCIE_7D2D_CONF=/etc/mcie-7d2d/panel.json MCIE_7D2D_DATA=/var/lib/mcie-7d2d \
     python3 /opt/mcie-7d2d-manager/app.py --set-password   # changer le mot de passe du panneau
```

## 11. Dépannage

| Problème | Solution |
|---|---|
| Les consoles ne voient pas le serveur | Onglet **Cross-play** : toutes les lignes doivent être vertes, aucun mod actif, 8 joueurs maximum. |
| « Version mismatch » à la connexion | Le joueur et le serveur n'ont pas la même version. Mettez à jour le serveur ou changez de branche (onglet Lancement). |
| Le serveur ralentit pendant la lune de sang | Réduisez `BloodMoonEnemyCount` et `MaxSpawnedZombies`, ou utilisez un processeur plus rapide. |
| Le serveur s'arrête tout seul | Il manque probablement de RAM. Vérifiez le calculateur, réduisez le monde, les joueurs ou les mods, ou ajoutez de la RAM ou du swap. |
| La console répond « Connexion impossible » | Le serveur est arrêté ou encore en démarrage, ou `TelnetEnabled` est désactivé. |
| Premier démarrage très long | La génération d'un monde aléatoire peut prendre 5 à 20 minutes. Suivez-la dans l'onglet Journaux. |

### Réglages, personnages, réseau local et clavier (version 2.0.0)

- **Un nouveau personnage à chaque partie ?** Depuis la 2.0.0, le monde est enregistré et le serveur arrêté proprement avant chaque arrêt (telnet `saveworld` puis `shutdown`). La console telnet doit rester activée (onglet Administration). « Profils de joueur fixes » est activé. **Ne changez pas** le nom de la partie, le monde, la graine ni la taille : c'est une nouvelle partie, donc un nouveau personnage. Copies de sécurité des personnages : `/var/lib/mcie-7d2d/sauvegardes-personnages`.
- **Réglages perdus ?** Enregistrez dans le panneau : `serverconfig.xml` est vérifié et recopié avant chaque démarrage (une copie abîmée est remplacée par la dernière sauvegarde valide).
- **Réseau local :** dans le jeu, *Rejoindre une partie › LAN*, ou *Se connecter à l'IP* avec l'adresse et le port affichés dans le tableau de bord (ligne « Réseau local (LAN) »).
- **Clavier en QWERTY après un redémarrage ?** Le service `mcie-clavier` réapplique la disposition choisie à chaque démarrage. Pour la changer : `sudo dpkg-reconfigure keyboard-configuration` puis `sudo systemctl restart mcie-clavier`. Les touches **dans le jeu** sont enregistrées sur le PC de chaque joueur, pas sur le serveur.
- **Message Steam au démarrage** (`SteamAPI_Init() failed`, `steamclient.so`) : corrigé automatiquement avant chaque démarrage (fichier `steam_appid.txt` et lien `~/.steam/sdk64/steamclient.so`). S'il revient, lancez « Mettre à jour 7 Days to Die » dans le tableau de bord.

## 12. Le serveur n'apparaît pas, apparaît en double ou « délai dépassé » en ligne

**Le nom ou le nombre de joueurs n'est pas celui du panneau.** Utilisez **« Enregistrer et redémarrer »**. Si vous cliquez seulement sur « Enregistrer » pendant que le serveur tourne, les réglages sont appliqués au **prochain démarrage**. Depuis la version de décembre 2026, le panneau les réapplique automatiquement juste avant chaque démarrage : il vérifie serverconfig.xml et le recopie dans le dossier du serveur.

**Le serveur apparaît deux fois dans la liste LAN.** Vérifiez que la machine n'a qu'une adresse IP sur le réseau local, avec une réservation DHCP sur le routeur.

**« Délai dépassé » en se connectant en ligne.** Dans presque tous les cas, le problème vient du réseau, pas du serveur :

1. **Le serveur est-il démarré ?** Regardez le tableau de bord du panneau (port 8090) : l'état doit être « en marche » et le journal ne doit pas montrer d'erreur. Le premier démarrage d'un monde aléatoire peut prendre plusieurs minutes.
2. **Testez d'abord sur le réseau local**, avec l'adresse locale du serveur (par exemple 192.168.0.x). Si cela fonctionne en local, le serveur va bien et le problème vient des redirections de ports.
3. **Ne testez pas l'adresse publique depuis votre propre réseau.** Beaucoup de box ne savent pas renvoyer vers l'intérieur une connexion faite à leur propre adresse publique (« NAT loopback » ou « hairpinning »). Le résultat est un « délai dépassé » alors que tout fonctionne. Testez depuis l'extérieur : un ami, ou votre PC en partage de connexion 4G ou 5G.
4. **Redirigez les ports** 26900/TCP, 26900/UDP et 26901 à 26903/UDP vers l'adresse locale du serveur.
   - **Double routeur (Freebox + routeur TP-Link) :** il faut deux redirections. Sur la **Freebox**, redirigez ces ports vers l'**adresse WAN du TP-Link** ; une autre solution est de mettre le TP-Link en DMZ de la Freebox. Sur le **TP-Link** (192.168.0.254), dans *Transfert NAT › Serveurs virtuels*, redirigez les mêmes ports vers l'**adresse locale du serveur**.
   - Donnez au serveur une **adresse fixe** : réservation DHCP sur le TP-Link.
5. **Freebox en IP partagée (« IPv4 full-stack » désactivé) :** les redirections de ports ne fonctionnent pas. Dans l'espace abonné Free, demandez une **IPv4 fullstack** (gratuit), puis redémarrez la Freebox.
6. **Connexion directe :** dans 7 Days to Die, menu Rejoindre une partie › Se connecter à une IP, `IP-PUBLIQUE` et port `26900`.
7. **Pare-feu :** Debian n'en installe pas par défaut. Si vous en avez ajouté un, ouvrez les mêmes ports.

Le portail de MCIE Dedicated Server Volume 1 (port 6090) affiche un **diagnostic réseau** : adresse locale, adresse publique et ports réellement ouverts par chaque serveur.
