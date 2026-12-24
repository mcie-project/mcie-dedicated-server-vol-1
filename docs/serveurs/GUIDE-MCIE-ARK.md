# Guide MCIE ARK Server Manager

Ce guide explique comment monter un serveur dédié **ARK: Survival Evolved** sous **Debian 13**. Le serveur se pilote ensuite depuis un navigateur.

![MCIE ARK Server Manager](../artwork/wallpaper-1920x1080.png)

---

## 1. Ce que contient la solution

| Élément | Rôle |
|---|---|
| **ISO MCIE ARK Server Manager** | Installe Debian 13 déjà préparé pour ARK (langue française, fuseau horaire ; clavier au choix, AZERTY français par défaut). Avant le partitionnement, elle affiche les besoins matériels. |
| **Assistant du premier démarrage** | Il vérifie la RAM et peut créer un fichier d'échange (swap). Il installe ensuite SteamCMD, télécharge le serveur ARK et configure le panneau. |
| **Panneau web** (port 9090) | Permet de régler tous les paramètres du jeu, les mods, la carte et les ports. Il démarre, arrête et met à jour le serveur. Il comprend aussi une console RCON et les journaux. |
| **install.sh** | Installe la même chose sur une Debian 13 déjà en place. Relancé, il met à jour une installation existante. |

---

## 2. Configuration requise

### Minimum et conseillé

| | Minimum | Conseillé |
|---|---|---|
| **Processeur** | 64 bits, 2 cœurs | 4 cœurs à fréquence élevée (ARK profite surtout de la vitesse d'un cœur) |
| **Mémoire (RAM)** | voir le calcul ci-dessous | voir le calcul ci-dessous |
| **Disque** | 40 Go | 60 Go ou plus, **SSD** |
| **Réseau** | Connexion Internet pour télécharger le jeu (≈ 18 Go) | Fibre, débit montant d'environ 1 Mbit/s par joueur (estimation) |

### Combien de RAM par joueur ?

La mémoire utilisée par un serveur ARK s'additionne ainsi :

1. **La carte seule**, sans joueur : de 3 à 12,5 Go. Les valeurs sont celles du wiki officiel d'ARK pour un monde neuf.

   | Carte | RAM de la carte |
   |---|---|
   | The Center, Scorched Earth, Aberration, Extinction, Valguero | 4 Go |
   | The Island | 4,5 Go |
   | Ragnarok, Fjordur | 5 Go |
   | Genesis partie 1 | 6 Go |
   | Crystal Isles | 6,5 Go |
   | Lost Island | 7 Go |
   | Genesis partie 2 | 12,5 Go |

2. **Chaque joueur connecté** ajoute en moyenne **50 à 150 Mo**. Le calcul retient 100 Mo pour le minimum et 150 Mo pour la valeur conseillée.
3. **Chaque mod** ajoute environ **300 Mo**. Cela dépend du mod.
4. **Debian 13 et le panneau** utilisent environ **1 Go**.
5. Une **marge de 25 %** s'ajoute à la valeur conseillée. Au fil des semaines, les bases, les créatures apprivoisées et les coffres augmentent la mémoire utilisée.

> **Formules utilisées partout (installeur, assistant, panneau) :**
> minimum = carte + joueurs × 0,10 Go + 1 Go
> conseillé = (carte + joueurs × 0,15 Go + 1 Go) × 1,25

### Exemple : 30 joueurs sur The Island

| Poste | RAM |
|---|---|
| Carte The Island | 4,5 Go |
| 30 joueurs × 100 à 150 Mo | 3 à 4,5 Go |
| Debian 13 | 1 Go |
| **Minimum pour lancer le jeu** | **8,5 Go** (une machine de 8 Go ne suffit pas sans swap) |
| **Conseillé** (+25 %) | **12,5 Go, soit 16 Go de RAM** |

### Tableau récapitulatif (sans mod)

| Joueurs | The Island<br>min / conseillé | Ragnarok<br>min / conseillé | Lost Island<br>min / conseillé | Genesis 2<br>min / conseillé |
|---|---|---|---|---|
| 5 | 6 / **8 Go** | 6,5 / **12 Go** | 8,5 / **12 Go** | 14 / **24 Go** |
| 10 | 6,5 / **12 Go** | 7 / **12 Go** | 9 / **12 Go** | 14,5 / **24 Go** |
| 20 | 7,5 / **12 Go** | 8 / **12 Go** | 10 / **16 Go** | 15,5 / **24 Go** |
| **30** | **8,5 / 16 Go** | 9 / **16 Go** | 11 / **16 Go** | 16,5 / **24 Go** |
| 50 | 10,5 / **24 Go** | 11 / **24 Go** | 13 / **24 Go** | 18,5 / **32 Go** |
| 70 | 12,5 / **24 Go** | 13 / **24 Go** | 15 / **24 Go** | 20,5 / **32 Go** |
| 100 | 15,5 / **32 Go** | 16 / **32 Go** | 18 / **32 Go** | 23,5 / **48 Go** |

La valeur en gras est arrondie à une taille de RAM courante (8, 12, 16, 24, 32, 48 Go).

Le **calculateur** du tableau de bord du panneau refait ce calcul avec votre carte, votre nombre de joueurs et vos mods. Il le compare aussi à la RAM réelle de la machine.

---

## 3. Plateformes et cross-play

| Plateforme | Peut rejoindre ce serveur ? |
|---|---|
| PC **Steam** | ✅ Oui |
| PC **Epic Games** | ✅ Oui, avec l'option « Cross-play PC Steam + Epic » (onglet Lancement). Les deux versions du jeu doivent être identiques et le serveur doit être **sans mod**. |
| **Xbox** One / Series | ❌ Non : la Xbox ne joue qu'avec la version PC du Microsoft Store, dans l'écosystème Microsoft |
| **PlayStation** 4 / 5 | ❌ Non : version isolée de toutes les autres |
| **Nintendo Switch** | ❌ Non : version isolée de toutes les autres |

Pour réunir PC, Xbox et PS5, il faut le remaster **ARK: Survival Ascended** (le jeu n'existe pas sur Switch ni PS4). Son serveur dédié ne fonctionne que sous **Windows**. Ce projet Debian ne peut donc pas l'héberger.

---

## 4. Créer la clé USB

1. Récupérez `mcie-ark-server-manager-2.0.0-debian13-amd64.iso`. Il se trouve dans la page **Releases** du dépôt GitHub, ou vous pouvez le construire vous-même (section 9).
2. Copiez-le sur une clé USB de 2 Go ou plus. **Le contenu de la clé sera effacé.**
   - Sous Windows : [Rufus](https://rufus.ie), en mode **DD** si Rufus le demande, ou balenaEtcher.
   - Sous Linux : `sudo dd if=mcie-ark-server-manager-2.0.0-debian13-amd64.iso of=/dev/sdX bs=4M status=progress oflag=sync`
3. Démarrez le serveur sur la clé (touche F12, F11, F8 ou Échap selon la carte mère). L'ISO démarre en BIOS comme en UEFI.

---

## 5. Installation pas à pas

1. **Menu de démarrage** : choisissez « Installer MCIE ARK Server Manager (graphique) ».
2. Langue et fuseau horaire sont préréglés en français. Clavier : pendant l'installation, la disposition du clavier est demandée avec **Français (AZERTY)** déjà sélectionné : appuyez sur Entrée pour garder l'AZERTY, ou choisissez la disposition du clavier de votre ordinateur (Belge, Suisse romande, Canadien français, QWERTY…). Ce choix est appliqué au système installé, et l'assistant du premier démarrage le vérifie avant de demander les mots de passe (test et changement possibles).
3. **Réseau** : le nom de machine proposé est `mcie-ark`. Branchez un câble réseau de préférence. La configuration réseau est **manuelle (obligatoire)**. L'installeur ne prend pas d'adresse automatique (DHCP) : il vous demande, l'un après l'autre, l'**adresse IP fixe** du serveur (par exemple `192.168.0.20`), le **masque** (`255.255.255.0` pour un réseau en 192.168.0.x), la **passerelle** (l'adresse de votre box ou de votre routeur, par exemple `192.168.0.254` pour un routeur TP-Link, `192.168.1.254` pour une Freebox seule) et le ou les **serveurs DNS** (l'adresse de la box, ou `1.1.1.1`). Choisissez une adresse **libre et hors de la plage DHCP** du routeur. Un serveur de jeu doit toujours garder la même adresse, sinon les redirections de ports cessent de fonctionner. Si une valeur est fausse, l'installeur ne pourra pas télécharger les paquets : revenez en arrière et corrigez-la. Au premier démarrage, l'assistant affiche la configuration réseau et permet de la **modifier**.
4. **Mots de passe** : l'installeur demande le mot de passe `root` puis crée votre compte utilisateur.
5. **Écrans MCIE**, avant le partitionnement :
   - **Bienvenue** : rappel de la configuration matérielle et des plateformes compatibles.
   - **Nombre de joueurs** : de 5 à 100.
   - **Carte** : la RAM de chaque carte est indiquée entre parenthèses.
   - **Configuration nécessaire** : le détail du calcul de RAM, le minimum, la valeur conseillée et la RAM de votre machine. Un verdict s'affiche ensuite : *OK*, *ATTENTION* (pas de marge) ou *INSUFFISANT*.
   - Si la RAM est insuffisante, vous pouvez revenir au choix des joueurs ou continuer quand même.
6. **Partitionnement** : choisissez le disque. « Assisté – utiliser un disque entier » convient très bien. **Le disque choisi est effacé.**
7. Debian s'installe : système minimal et serveur SSH, sans bureau. Les dépôts `contrib` et `non-free` sont activés, car SteamCMD en a besoin.
8. Retirez la clé et redémarrez.

## 6. Premier démarrage

L'assistant s'ouvre tout seul sur l'écran de la machine :

1. **Vérification d'Internet.** Sans connexion, vous pouvez réessayer, ou relancer plus tard avec `sudo /opt/mcie-ark-installer/iso/mcie-firstboot.sh`.
2. **Confirmation des joueurs et de la carte**, avec un nouveau calcul de la RAM.
3. **Fichier d'échange (swap)** : si la RAM est juste, l'assistant propose de créer un swap de 4 à 16 Go. Il évite les plantages, mais un serveur qui utilise beaucoup son swap devient lent.
4. **Mot de passe du panneau web** (utilisateur `admin`).
5. **Installation de SteamCMD et téléchargement d'ARK** : environ 18 Go, de 20 à 60 minutes.
6. **Résumé** : adresse du panneau, mot de passe administrateur du jeu et ports à ouvrir.

Le serveur ARK démarre ensuite tout seul. Le premier lancement prend 2 à 5 minutes. Il redémarre aussi avec la machine.

---

## 7. Le panneau web

Ouvrez `http://<adresse-du-serveur>:9090` et connectez-vous avec l'utilisateur `admin`.

| Onglet | Contenu |
|---|---|
| **Tableau de bord** | État du serveur, boutons Démarrer, Redémarrer et Arrêter. Utilisation de la RAM (dont celle d'ARK), du disque et du processeur. Mise à jour d'ARK et calculateur de RAM. |
| **Général** | Nom du serveur, nombre de joueurs, message du jour, mots de passe, PvE/PvP, Hardcore, difficulté (niveau maximum des créatures), vue 3e personne, carte, chat, sauvegarde automatique. |
| **Taux** | XP, apprivoisement, récolte, cycle jour/nuit, cultures, pourrissement, butin. Préréglages **×1, ×2, ×3, ×5 et ×10** en un clic. |
| **Joueurs** | Dégâts, résistance, faim, soif, endurance, réinitialisations, taille des tribus, tir ami. |
| **Créatures** | Dégâts, résistance, densité des créatures sauvages, limites d'apprivoisement, volants, abandon. |
| **Élevage** | Accouplement, éclosion, croissance des bébés, empreinte, câlins. |
| **Structures** | Solidité, limites de construction, ramassage, grottes, abandon. |
| **Stats par niveau** | Tableau des 12 statistiques pour les joueurs et les créatures (sauvages et apprivoisées). |
| **Mods & cluster** | Mods du Workshop dans l'ordre de chargement, transferts entre serveurs. |
| **Lancement** | Carte, ports, RCON, BattlEye, cross-play Steam + Epic, gestion automatique des mods, cluster. La commande générée est affichée. |
| **Fichiers INI** | Édition directe de `GameUserSettings.ini` et `Game.ini`. Une copie est faite avant chaque enregistrement et les 40 dernières sont gardées. Vous pouvez en restaurer une. |
| **Console RCON** | Sauvegarder le monde, lister les joueurs connectés, envoyer un message à tous, saisir des commandes libres. |
| **Journaux** | Journal d'ARK, journal du service et journal de la dernière mise à jour. |

**Bon à savoir**

- Un réglage laissé **vide** garde la valeur par défaut du jeu. Un point orange signale un réglage présent dans les fichiers.
- Quand ARK s'arrête, il **réécrit `GameUserSettings.ini`**. Utilisez donc **« Enregistrer et redémarrer »** quand le serveur tourne. Le panneau sauvegarde alors le monde, arrête proprement, écrit les fichiers puis relance.
- Le panneau fonctionne aussi **hors ligne**. Ouvrez `panel/index.html` dans un navigateur, cliquez sur **Importer** pour charger vos fichiers `.ini`, modifiez-les, puis cliquez sur **Exporter**.

---

## 8. Réseau : ports à ouvrir

| Port | Protocole | Rôle | À rediriger sur la box ? |
|---|---|---|---|
| 7777 | UDP | Jeu | ✅ Oui |
| 7778 | UDP | Jeu (port de jeu + 1) | ✅ Oui |
| 27015 | UDP | Liste des serveurs Steam | ✅ Oui |
| 27020 | TCP | RCON | ❌ Non, réseau local uniquement |
| 9090 | TCP | Panneau web | ❌ Non, réseau local ou VPN uniquement |

Donnez une **adresse IP fixe** au serveur (bail DHCP réservé). Si un routeur se trouve derrière la box (double NAT), redirigez les ports sur la box **et** sur le routeur.

Pour rejoindre le serveur depuis le jeu : *Rejoindre ARK* → filtre *Non officiel*, puis cherchez le nom du serveur. Depuis Steam, vous pouvez aussi utiliser *Afficher → Serveurs → Favoris → Ajouter un serveur* avec `IP_publique:27015`.

---

## 9. Installer sans l'ISO / construire l'ISO

**Sur une Debian 13 existante** (fichier `mcie-ark-server-manager-2.0.0-debian13.zip` de la Release) :
```bash
unzip mcie-ark-server-manager-2.0.0-debian13.zip && cd mcie-ark-server-manager-2.0.0
sudo sh install.sh --with-ark --players 30 --map TheIsland --start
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
| Serveur ARK | `/home/ark/arkserver` |
| Fichiers de configuration du jeu | `/home/ark/arkserver/ShooterGame/Saved/Config/LinuxServer/` |
| Sauvegardes du monde | `/home/ark/arkserver/ShooterGame/Saved/SavedArks/` |
| Panneau | `/opt/mcie-ark-server-manager` |
| Réglages du panneau | `/etc/mcie-ark/` |
| Données du panneau (lancement, copies des .ini) | `/var/lib/mcie-ark/` |

```bash
sudo systemctl status ark-server          # état du serveur ARK
sudo systemctl status mcie-ark-panel      # état du panneau
sudo journalctl -u ark-server -f          # journal en direct
sudo -u ark MCIE_ARK_CONF=/etc/mcie-ark/panel.json MCIE_ARK_DATA=/var/lib/mcie-ark \
     python3 /opt/mcie-ark-server-manager/app.py --set-password   # changer le mot de passe du panneau
```

## 11. Dépannage

| Problème | Solution |
|---|---|
| Le serveur n'apparaît pas dans la liste | Attendez 5 minutes après le démarrage. Vérifiez la redirection de 27015/UDP et cherchez avec le filtre « Non officiel ». |
| Le serveur s'arrête tout seul | Il manque probablement de RAM. Vérifiez le tableau de bord et le calculateur, réduisez le nombre de joueurs ou de mods, ou ajoutez de la RAM ou du swap. |
| « Mot de passe RCON refusé » | Définissez le mot de passe administrateur dans l'onglet Général, puis cliquez sur « Enregistrer et redémarrer ». |
| Mes réglages disparaissent | Ils ont été enregistrés pendant que le serveur tournait : utilisez « Enregistrer et redémarrer ». |
| Les joueurs Epic ne voient pas le serveur | Activez « Cross-play PC Steam + Epic » et retirez tous les mods. |
| Mise à jour d'ARK | Bouton « Mettre à jour » du tableau de bord, serveur arrêté. Le suivi se fait dans l'onglet Journaux. |

### Réglages, personnages, réseau local et clavier (version 2.0.0)

- **Les réglages reviennent aux valeurs par défaut ?** Depuis la 2.0.0, ce que vous enregistrez dans le panneau est gardé dans une copie de référence (`/var/lib/mcie-ark/config`) et réappliqué avant chaque démarrage. Modifiez donc les réglages **dans le panneau** (onglets ou « Fichiers INI »), pas directement dans les fichiers du serveur.
- **Un nouveau personnage à chaque partie ?** Le monde et les personnages sont maintenant enregistrés avant chaque arrêt (RCON `saveworld`). Le RCON doit rester activé (onglet Lancement) avec un mot de passe admin. Ne changez pas la carte ni le « Dossier de sauvegarde » : ce serait une autre partie. Copies de sécurité : `/var/lib/mcie-ark/sauvegardes-monde`.
- **Serveur absent de l'onglet LAN ?** Laissez « Adresse IP d'écoute » vide (onglet Lancement), cochez « Afficher les serveurs vides » dans ARK, ou ouvrez la console (Tab) et tapez `open IP_DU_SERVEUR:7777`. L'adresse exacte est affichée dans le tableau de bord, ligne « Réseau local (LAN) ».
- **Clavier en QWERTY après un redémarrage ?** Le service `mcie-clavier` réapplique la disposition choisie à chaque démarrage. Pour la changer : `sudo dpkg-reconfigure keyboard-configuration` puis `sudo systemctl restart mcie-clavier`. Les touches **dans le jeu** sont enregistrées sur le PC de chaque joueur, pas sur le serveur.
- **Message Steam au démarrage** (`SteamAPI_Init() failed`, `steamclient.so`) : corrigé automatiquement avant chaque démarrage (fichier `steam_appid.txt` et lien `~/.steam/sdk64/steamclient.so`). S'il revient, lancez « Mettre à jour ARK » dans le tableau de bord pour réinstaller SteamCMD et le serveur.

## 12. Le serveur n'apparaît pas, apparaît en double ou « délai dépassé » en ligne

**Le nom ou le nombre de joueurs n'est pas celui du panneau.** Utilisez **« Enregistrer et redémarrer »**. Si vous cliquez seulement sur « Enregistrer » pendant que le serveur tourne, les réglages sont appliqués au **prochain démarrage**. Depuis la version de décembre 2026, le panneau les réapplique automatiquement juste avant chaque démarrage, et passe le nom (SessionName) et le nombre de joueurs (MaxPlayers) sur la ligne de commande, car ARK réécrit ses fichiers en s'arrêtant.

**Le serveur n'apparaît pas ou apparaît deux fois dans la liste LAN.** Depuis la 2.0.0, l'adresse d'écoute n'est plus imposée : laissez « Adresse IP d'écoute » vide dans l'onglet Lancement pour que le serveur soit visible dans l'onglet LAN. Seulement si la machine a plusieurs cartes réseau et que le serveur apparaît en double, indiquez-y l'adresse locale affichée dans le tableau de bord, puis redémarrez.

**« Délai dépassé » en se connectant en ligne.** Dans presque tous les cas, le problème vient du réseau, pas du serveur :

1. **Le serveur est-il démarré ?** Regardez le tableau de bord du panneau (port 9090) : l'état doit être « en marche » et le journal ne doit pas montrer d'erreur. ARK met de 2 à 5 minutes à démarrer.
2. **Testez d'abord sur le réseau local**, avec l'adresse locale du serveur (par exemple 192.168.0.x). Si cela fonctionne en local, le serveur va bien et le problème vient des redirections de ports.
3. **Ne testez pas l'adresse publique depuis votre propre réseau.** Beaucoup de box ne savent pas renvoyer vers l'intérieur une connexion faite à leur propre adresse publique (« NAT loopback » ou « hairpinning »). Le résultat est un « délai dépassé » alors que tout fonctionne. Testez depuis l'extérieur : un ami, ou votre PC en partage de connexion 4G ou 5G.
4. **Redirigez les ports** 7777/UDP, 7778/UDP et 27015/UDP vers l'adresse locale du serveur.
   - **Double routeur (Freebox + routeur TP-Link) :** il faut deux redirections. Sur la **Freebox**, redirigez ces ports vers l'**adresse WAN du TP-Link** ; une autre solution est de mettre le TP-Link en DMZ de la Freebox. Sur le **TP-Link** (192.168.0.254), dans *Transfert NAT › Serveurs virtuels*, redirigez les mêmes ports vers l'**adresse locale du serveur**.
   - Donnez au serveur une **adresse fixe** : réservation DHCP sur le TP-Link.
5. **Freebox en IP partagée (« IPv4 full-stack » désactivé) :** les redirections de ports ne fonctionnent pas. Dans l'espace abonné Free, demandez une **IPv4 fullstack** (gratuit), puis redémarrez la Freebox.
6. **Connexion directe :** dans ARK, ouvrez la console (touche Tab) et tapez `open IP-PUBLIQUE:7777`, ou ajoutez le serveur en favori dans Steam (Affichage › Serveurs de jeu › Favoris › Ajouter, `IP-PUBLIQUE:27015`).
7. **Pare-feu :** Debian n'en installe pas par défaut. Si vous en avez ajouté un, ouvrez les mêmes ports.

Le portail de MCIE Dedicated Server Volume 1 (port 6090) affiche un **diagnostic réseau** : adresse locale, adresse publique et ports réellement ouverts par chaque serveur.
