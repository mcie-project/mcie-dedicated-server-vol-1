# Guide d'installation et d'utilisation — MCIE Dedicated Server Volume 1

**MCIE Dedicated Server Volume 1** rassemble trois serveurs de jeu dédiés sur une seule machine **Debian 13**. Chaque serveur est **indépendant** : vous pouvez en installer un, deux ou les trois, et les démarrer ou les arrêter séparément.

![MCIE Dedicated Server Volume 1](../artwork/wallpaper-1920x1080.png)

---

## 1. Les trois serveurs de la solution

| Serveur | Jeu | Panneau d'administration | Joueurs par défaut | Qui peut se connecter |
|---|---|---|---|---|
| **MCIE ARK Server Manager** | serveur dédié **ARK: Survival Evolved** | `http://IP:9090` | 20 | PC (Steam et Epic Games) |
| **MCIE 7D2D Manager** | serveur dédié **7 Days to Die** | `http://IP:8090` | 20 | PC Steam ; PS5 et Xbox Series avec le cross-play (8 joueurs maximum) |
| **MCIE GTA RP Manager** | serveur **GTA RP** (roleplay) avec FiveM, txAdmin et MariaDB | `http://IP:7090` | 20 | PC avec GTA V pour PC et FiveM |
| **Portail d'administration** | l'ensemble des serveurs | **`http://IP:6090`** | — | — |

Le **portail d'administration (port 6090)** est la page d'accueil de la solution. Il permet de :
- voir l'état de chaque serveur et la mémoire qu'il utilise ;
- démarrer, redémarrer et arrêter chaque serveur séparément ;
- choisir les serveurs qui démarrent automatiquement avec la machine ;
- ouvrir le panneau de chaque jeu pour le régler en détail ;
- calculer la configuration nécessaire pour faire tourner plusieurs serveurs en même temps ;
- retrouver les ports à ouvrir sur la box.

Le guide complet de chaque serveur est fourni avec la solution : `docs/serveurs/` (Markdown, HTML et PDF).

---

## 2. Configuration requise

### 2.1 Combien de mémoire consomme chaque serveur ?

| Serveur | Socle (le jeu sans joueur) | Par joueur connecté |
|---|---|---|
| ARK: Survival Evolved | la carte : 4 à 4,5 Go (The Island 4,5 Go ; Genesis 2 jusqu'à 12,5 Go) | 100 à 150 Mo |
| 7 Days to Die | le monde : 4 Go (Navezgane ou 6K), 5 Go (8K), 6 Go (10K) | 200 à 400 Mo |
| GTA RP (FiveM) | FXServer + txAdmin + base RP + MariaDB : 2 Go (3,5 Go avec beaucoup de cartes et de véhicules ajoutés) | 100 à 200 Mo |
| Debian 13 + panneaux + portail | 1 Go, **compté une seule fois** | — |

> **Formules utilisées partout (installeur de l'ISO, assistant du premier démarrage, portail, `install.sh`) :**
> minimum = somme des socles + somme (joueurs × consommation basse) + 1 Go
> conseillé = (somme des socles + somme (joueurs × consommation haute) + 1 Go) × 1,25 ; 8 Go au moins si 7 Days to Die en fait partie
> La quantité de RAM conseillée est arrondie à la taille de mémoire courante la plus proche (4, 8, 12, 16, 24, 32, 48, 64 Go…).

**Un serveur arrêté ne consomme pas de mémoire.** Si la machine n'a pas assez de RAM pour faire tourner les trois serveurs ensemble, vous pouvez quand même les installer tous et les faire tourner l'un après l'autre depuis le portail.

### 2.2 Configuration minimum : 20 joueurs sur chaque serveur

Valeurs pour **20 joueurs par serveur** : ARK sur The Island, 7 Days to Die sur Navezgane, GTA RP avec la base RP et quelques scripts.

#### Un seul serveur

| Serveur seul | RAM minimum | RAM conseillée | Processeur (64 bits) | Disque |
|---|---|---|---|---|
| ARK: Survival Evolved | **7,5 Go** | 10,6 Go → **12 Go** | 2 cœurs mini, 4 conseillés | 40 Go mini, 60 Go SSD conseillés |
| 7 Days to Die | **9 Go** | 16,3 Go → **16 Go** | 4 cœurs mini, 6 conseillés | 60 Go mini, 100 Go SSD conseillés |
| GTA RP (FiveM) | **5 Go** | 8,8 Go → **12 Go** | 2 cœurs mini, 4 conseillés | 40 Go mini, 60 Go SSD conseillés |

#### Plusieurs serveurs **en même temps**

| Serveurs qui tournent ensemble (20 joueurs chacun) | RAM minimum | RAM conseillée | Processeur (64 bits) | Disque |
|---|---|---|---|---|
| ARK + GTA RP | **11,5 Go** | 18,1 Go → **24 Go** | 4 cœurs mini, 6 conseillés | 70 Go mini, 110 Go SSD conseillés |
| 7 Days to Die + GTA RP | **13 Go** | 23,8 Go → **24 Go** | 6 cœurs mini, 8 conseillés | 90 Go mini, 150 Go SSD conseillés |
| ARK + 7 Days to Die | **15,5 Go** | 25,6 Go → **32 Go** | 6 cœurs mini, 8 conseillés | 90 Go mini, 150 Go SSD conseillés |
| **Les trois serveurs (60 joueurs au total)** | **19,5 Go** | 33,1 Go → **32 Go** | **8 cœurs mini, 10 conseillés** | **120 Go mini, 200 Go SSD conseillés** |

**Détail du calcul pour les trois serveurs à 20 joueurs :**

| Poste | Minimum | Conseillé (avant marge) |
|---|---|---|
| ARK : The Island 4,5 Go + 20 × 0,10 à 0,15 Go | 6,5 Go | 7,5 Go |
| 7 Days to Die : Navezgane 4 Go + 20 × 0,2 à 0,4 Go | 8 Go | 12 Go |
| GTA RP : 2 Go + 20 × 0,1 à 0,2 Go | 4 Go | 6 Go |
| Debian 13, panneaux et portail | 1 Go | 1 Go |
| **Total** | **19,5 Go** | 26,5 Go × 1,25 = **33,1 Go** |

> **Exemple de machine pour les trois serveurs à 20 joueurs :** processeur 8 cœurs récent à fréquence élevée (type Ryzen 7 ou Core i7), **32 Go de RAM**, SSD NVMe de 250 Go, connexion fibre. Avec 64 Go de RAM, il reste de la place pour des cartes plus grandes, des mods et davantage de joueurs.

**Réseau.** La fibre est conseillée. Il faut aussi une IP fixe sur le réseau local (bail DHCP réservé sur la box ou le routeur). Pour le débit montant, comptez environ 0,5 à 1 Mbit/s par joueur connecté ; c'est une estimation qui varie selon le jeu et les mods.

**Processeur.** Les trois jeux dépendent surtout de la vitesse d'un cœur. Un processeur récent à fréquence élevée vaut mieux qu'un grand nombre de cœurs lents. Pendant la lune de sang, 7 Days to Die est le plus exigeant.

---

## 3. Créer la clé USB

1. Récupérez `mcie-dedicated-server-vol-1-2.0.0-debian13-amd64.iso`. Il se trouve dans les **Releases** du dépôt GitHub, ou vous pouvez le construire vous-même (section 9).
2. Copiez l'ISO sur une clé USB d'au moins 2 Go. **Le contenu de la clé est effacé.**
   - Sous Windows : **Rufus**, en mode **DD** quand il le demande. balenaEtcher et Ventoy conviennent aussi.
   - Sous Linux : `sudo dd if=mcie-dedicated-server-vol-1-2.0.0-debian13-amd64.iso of=/dev/sdX bs=4M status=progress oflag=sync`
3. Démarrez la machine sur la clé : touche F12, F11, F8 ou Échap selon la carte mère. L'ISO démarre en mode BIOS comme en UEFI.

## 4. Installation pas à pas

1. Dans le menu de démarrage, choisissez **« Installer MCIE Dedicated Server Volume 1 »**, en mode graphique ou texte.
2. **Clavier** : la disposition est demandée, avec **Français (AZERTY)** déjà sélectionné. Appuyez sur Entrée pour garder l'AZERTY, ou choisissez la disposition de votre clavier (belge, suisse romand, canadien français, QWERTY…). La langue française et le fuseau horaire de Paris sont préréglés. Le nom de machine proposé est `mcie-ds-vol1`.
3. **Réseau : configuration manuelle (obligatoire).** L'installeur ne prend pas d'adresse automatique (DHCP) : il vous demande, l'un après l'autre, l'**adresse IP fixe** du serveur (par exemple `192.168.0.20`), le **masque** (`255.255.255.0` pour un réseau en 192.168.0.x), la **passerelle** (l'adresse de votre box ou de votre routeur, par exemple `192.168.0.254` pour un routeur TP-Link, `192.168.1.254` pour une Freebox seule) et le ou les **serveurs DNS** (l'adresse de la box, ou `1.1.1.1`). Choisissez une adresse **libre et hors de la plage DHCP** du routeur. Un serveur de jeu doit toujours garder la même adresse, sinon les redirections de ports cessent de fonctionner. Si une valeur est fausse, l'installeur ne pourra pas télécharger les paquets : revenez en arrière et corrigez-la. Au premier démarrage, l'assistant affiche la configuration réseau et permet de la **modifier**.
4. **Mots de passe** : l'installeur demande le mot de passe `root`, puis crée votre compte utilisateur.
5. **Écrans MCIE**, avant le partitionnement :
   - **Bienvenue** : présentation des trois serveurs et des ports.
   - **Serveurs à installer** : les trois sont cochés par défaut. Utilisez la barre d'espace pour cocher ou décocher.
   - Pour **ARK** : le nombre de joueurs (20 par défaut) et la carte.
   - Pour **7 Days to Die** : le cross-play PS5 et Xbox Series (« Non » par défaut, car il limite le serveur à 8 joueurs), le nombre de joueurs (20 par défaut) et le monde.
   - Pour **GTA RP** : le nombre de joueurs (20 par défaut) et la base RP (ESX Legacy ou QBCore).
   - **Configuration nécessaire** : la mémoire, le processeur et le disque nécessaires pour faire tourner les serveurs choisis **en même temps**, comparés à votre machine, avec un verdict : *OK*, *ATTENTION* ou *INSUFFISANT*.
6. **Partitionnement** : choisissez le disque. « Assisté – utiliser un disque entier » convient. **Le disque choisi est effacé.**
7. À la fin, retirez la clé et redémarrez.

## 5. Premier démarrage

L'assistant s'ouvre tout seul sur l'écran de la machine :

1. **Clavier** : il affiche la disposition utilisée et permet de la tester ou de la changer avant les mots de passe.
2. **Réseau** : il affiche l'adresse IP fixe, la passerelle et le DNS saisis pendant l'installation. Bouton **« Modifier »** pour les corriger ; en cas d'absence d'Internet, il propose aussi de modifier le réseau.
3. **Connexion Internet** : il vérifie l'accès à Debian, à Steam et à FiveM.
4. **Serveurs et joueurs** : il fait confirmer les serveurs à installer et le nombre de joueurs, puis recalcule la configuration nécessaire.
5. **Fichier d'échange (swap)** : il en propose un si la RAM est juste.
6. **GTA RP** : il demande la clé de licence FiveM. Elle est facultative à cette étape et gratuite sur https://portal.cfx.re.
7. **Mot de passe d'administration** : utilisateur `admin`. Ce même mot de passe sert au portail (6090) et aux panneaux des trois serveurs.
8. **Installation** : l'assistant télécharge et installe les serveurs, ce qui prend de 30 à 90 minutes selon la connexion. ARK pèse environ 18 Go, 7 Days to Die environ 12 Go et FiveM environ 1 Go.

L'écran final récapitule :
- l'adresse du portail ;
- l'adresse du panneau de chaque serveur ;
- le mot de passe administrateur d'ARK et le mot de passe telnet de 7 Days to Die ;
- les ports à rediriger sur la box.

**Dernière étape pour GTA RP (10 minutes) :** ouvrez le panneau `http://IP:7090`, onglet **Démarrage**. Il donne le code PIN de txAdmin et guide le déploiement de la base RP. La base de données est déjà prête.

---

## 6. Le portail d'administration (port 6090)

Ouvrez `http://<adresse-du-serveur>:6090` et connectez-vous avec l'utilisateur `admin`.

| Zone | Contenu |
|---|---|
| **Bandeau** | Nom de la machine, nombre de cœurs, RAM, version de la solution. |
| **Indicateurs** | Mémoire utilisée, disque, charge du processeur, fichier d'échange. |
| **Une carte par serveur** | État (en marche ou arrêté), mémoire utilisée par le jeu, durée de fonctionnement, joueurs, carte, monde ou base RP. Boutons **Démarrer**, **Redémarrer**, **Arrêter** et **Ouvrir le panneau**, et la case **« Démarrer automatiquement avec la machine »**. |
| **Calculateur** | Cochez les serveurs qui tourneront ensemble et réglez les joueurs et la carte : le portail affiche la RAM minimum et conseillée, le processeur et le disque, et dit si la machine convient. |
| **Ports** | Ports à rediriger sur la box et ports réservés au réseau local, pour chaque serveur. |

**Faire tourner les serveurs indépendamment :**
- **Un seul serveur à la fois** : arrêtez les autres et décochez « Démarrer automatiquement » sur ceux que vous n'utilisez pas. Leur mémoire est libérée.
- **Deux ou trois serveurs ensemble** : vérifiez d'abord dans le calculateur que la machine a assez de RAM.
- Les **réglages de chaque jeu** se font dans son propre panneau : options d'ARK, `serverconfig.xml` de 7 Days to Die, `server.cfg` de GTA RP, nombre de joueurs, mods et ressources, sauvegardes, mises à jour. Le détail est dans le guide de chaque serveur, `docs/serveurs/`.

## 7. Réseau : ports à ouvrir

| Serveur | À rediriger sur la box vers ce serveur | Réseau local ou VPN uniquement |
|---|---|---|
| ARK: Survival Evolved | 7777/UDP, 7778/UDP, 27015/UDP | 9090/TCP (panneau), 27020/TCP (RCON) |
| 7 Days to Die | 26900/TCP+UDP, 26901-26903/UDP | 8090/TCP (panneau), 8081/TCP (telnet), 8080/TCP |
| GTA RP (FiveM) | 30120/TCP+UDP | 7090/TCP (panneau), 40120/TCP (txAdmin), 3306 (MariaDB) |
| Portail | — | **6090/TCP** |

Les ports des trois jeux sont différents, donc les serveurs peuvent fonctionner en même temps sans conflit. Si un routeur se trouve derrière la box (double NAT), redirigez les ports sur la box **et** sur le routeur.

## 8. Ajouter, mettre à jour ou retirer un serveur

```bash
# ajouter un serveur qui n'avait pas été choisi (ex. : GTA RP, 20 joueurs)
sudo sh /opt/mcie-ds-installer/install.sh --servers gtarp --gtarp-players 20

# mettre à jour la solution (panneaux et portail ; configuration, mondes et mots de passe conservés)
unzip mcie-dedicated-server-vol-1-<version>-debian13.zip && cd mcie-dedicated-server-vol-1-<version>
sudo sh install.sh --panels-only

# ne plus utiliser un serveur : l'arrêter et décocher « Démarrer automatiquement » dans le portail
```

## 9. Installer sans l'ISO / construire l'ISO

**Sur une Debian 13 existante** (fichier `mcie-dedicated-server-vol-1-2.0.0-debian13.zip` de la Release) :
```bash
unzip mcie-dedicated-server-vol-1-2.0.0-debian13.zip && cd mcie-dedicated-server-vol-1-2.0.0
sudo sh install.sh                                   # questions : serveurs, puis mot de passe
sudo sh install.sh --servers ark,7d2d,gtarp --yes --start   # les trois, 20 joueurs chacun
```
Options : `--ark-players`, `--ark-map`, `--7d2d-players`, `--7d2d-world`, `--crossplay`, `--gtarp-players`, `--framework esx|qbcore` et `--license`. La liste complète s'affiche avec `sudo sh install.sh --help`.

**Construire l'ISO** (sur Debian, Ubuntu ou WSL) :
```bash
sudo apt-get install xorriso cpio gzip curl
bash iso/construire-iso.sh debian-13.X.0-amd64-netinst.iso   # ou sans argument : téléchargement automatique
```
GitHub construit aussi l'ISO à chaque étiquette `v*` et la joint à la Release. Pour publier : `publier/publier-github.bat` (Windows) ou `publier/publier-github.sh` (Linux). Mode d'emploi : `publier/LISEZ-MOI.md`.

## 10. Emplacements et commandes utiles

| Quoi | Où |
|---|---|
| Solution (installeur, pour ajouter un serveur) | `/opt/mcie-ds-installer` |
| Portail | `/opt/mcie-dedicated-server-vol-1/portail`, configuration dans `/etc/mcie-ds` |
| ARK: Survival Evolved | panneau `/opt/mcie-ark-server-manager`, jeu dans `/home/ark`, configuration dans `/etc/mcie-ark` |
| 7 Days to Die | panneau `/opt/mcie-7d2d-manager`, jeu dans `/home/sdtd`, configuration dans `/etc/mcie-7d2d` |
| GTA RP | panneau `/opt/mcie-gtarp-manager`, FXServer et txAdmin dans `/home/fivem`, configuration dans `/etc/mcie-gtarp` |
| Journal de l'installation | `/var/log/mcie-ds-install.log` |

```bash
sudo systemctl status mcie-ds-portail                    # portail (6090)
sudo systemctl status ark-server 7dtd-server mcie-fivem  # les trois jeux
sudo systemctl stop 7dtd-server                          # arrêter un seul serveur
sudo env MCIE_DS_CONF=/etc/mcie-ds/portail.json python3 /opt/mcie-dedicated-server-vol-1/portail/app.py --set-password
sudo systemctl restart mcie-ds-portail                   # après un changement de mot de passe
```
Pour changer le mot de passe du panneau d'un serveur, suivez la commande indiquée dans son guide (`docs/serveurs/`).

## 11. Dépannage

| Problème | Solution |
|---|---|
| Un serveur s'arrête tout seul ou le système ralentit | La mémoire est pleine. Regardez le portail : arrêtez un serveur, baissez le nombre de joueurs ou ajoutez de la RAM. Le calculateur indique ce qu'il faut. |
| Un serveur n'apparaît pas dans la liste du jeu | Vérifiez la redirection de ses ports (section 7) et attendez quelques minutes. ARK met de 2 à 5 minutes à démarrer. |
| Le nom ou le nombre de joueurs n'est pas celui du panneau | Utilisez « Enregistrer et redémarrer » dans le panneau du jeu. Un réglage enregistré pendant que le serveur tourne est appliqué au prochain démarrage. Depuis la version 2.0.0, il est toujours réappliqué : ARK reçoit aussi le nom et le nombre de joueurs sur la ligne de commande, et le titre de la liste FiveM suit le nom du serveur. |
| ARK apparaît deux fois dans la liste LAN | Mettez à jour en 2.0.0, puis redémarrez ARK : l'adresse d'écoute est maintenant fixée. |
| L'installation d'un serveur a échoué | Les autres serveurs sont installés quand même. Consultez `/var/log/mcie-ds-install.log`, puis relancez `sudo sh /opt/mcie-ds-installer/install.sh --servers <nom>`. |
| Portail injoignable | `sudo systemctl status mcie-ds-portail`. Vérifiez que vous êtes sur le réseau local et que vous utilisez le port 6090. |
| GTA RP : « license key » | Saisissez la clé dans le panneau 7090, onglet Serveur. |
| 7 Days to Die : cross-play refusé | Le cross-play impose 8 joueurs maximum, aucun mod et un monde de 8K maximum. Le panneau 8090 vérifie ces conditions. |

---

ARK: Survival Evolved est une marque de Studio Wildcard. 7 Days to Die est une marque de The Fun Pimps. GTA V est une marque de Rockstar Games et FiveM appartient à Cfx.re. Ce projet communautaire n'est ni affilié à ces sociétés ni approuvé par elles. Les serveurs sont téléchargés depuis leurs sources officielles (SteamCMD et Cfx.re).

### Réglages, personnages, réseau local, Steam et clavier (version 2.0.0)

- **Réglages remis par défaut au redémarrage ?** Corrigé dans les trois panneaux : ce que vous enregistrez est réappliqué avant chaque démarrage, même quand le serveur est redémarré depuis le portail ou après une extinction de la machine. Faites vos réglages **dans les panneaux** (9090, 8090, 7090).
- **Nouveau personnage à chaque partie ?** Avant chaque arrêt, ARK (RCON), 7 Days to Die (telnet) et FiveM (déconnexion propre des joueurs) enregistrent maintenant le monde et les personnages. Ne changez pas la carte, le nom de partie ou le monde d'un serveur déjà utilisé. Copies de sécurité automatiques : `/var/lib/mcie-ark/sauvegardes-monde` et `/var/lib/mcie-7d2d/sauvegardes-personnages`.
- **Message Steam au démarrage :** corrigé automatiquement (fichier `steam_appid.txt` et lien `~/.steam/sdk64/steamclient.so` pour ARK et 7 Days to Die, `set steam_webApiKey none` pour FiveM).
- **Réseau local :** la section « Diagnostic réseau » du portail affiche l'adresse locale, les ports réellement utilisés et, pour chaque jeu, comment se connecter en LAN. Les mêmes informations sont dans le tableau de bord de chaque panneau.
- **Clavier :** le service `mcie-clavier` réapplique la disposition choisie à chaque démarrage. Pour la changer : `sudo dpkg-reconfigure keyboard-configuration` puis `sudo systemctl restart mcie-clavier`. Les touches **dans les jeux** sont enregistrées sur le PC de chaque joueur.

## 12. « Délai dépassé » en se connectant en ligne

Le portail (port 6090) a une zone **Diagnostic réseau**. Elle indique l'adresse locale du serveur, son adresse publique, et si les ports de chaque jeu sont **à l'écoute**. Si les ports sont à l'écoute mais que la connexion échoue, le serveur fonctionne : le blocage vient du réseau.

1. **Testez d'abord sur le réseau local**, avec l'adresse locale du serveur. Si cela fonctionne en local, le serveur va bien.
2. **Ne testez pas l'adresse publique depuis votre propre réseau.** Beaucoup de box ne renvoient pas vers l'intérieur une connexion faite à leur propre adresse publique (« NAT loopback »), ce qui donne un « délai dépassé ». Testez depuis l'extérieur : un ami, ou un PC en partage de connexion 4G ou 5G.
3. **Double routeur Freebox + TP-Link : il faut deux redirections.**
   - Sur la Freebox, redirigez les ports des jeux vers l'adresse WAN du TP-Link, ou mettez le TP-Link en DMZ.
   - Sur le TP-Link (192.168.0.254, *Transfert NAT › Serveurs virtuels*), redirigez les mêmes ports vers l'adresse locale du serveur, et réservez cette adresse dans le DHCP.
4. **Ports à rediriger :**
   - ARK : 7777/UDP, 7778/UDP et 27015/UDP ;
   - 7 Days to Die : 26900/TCP+UDP et 26901 à 26903/UDP ;
   - GTA RP : 30120/TCP+UDP.
5. **Freebox en IP partagée :** les redirections ne fonctionnent pas. Demandez une **IPv4 fullstack** (gratuite) dans l'espace abonné Free, puis redémarrez la Freebox.
6. **Se connecter directement :**
   - ARK : console (Tab) puis `open IP-PUBLIQUE:7777` ;
   - 7 Days to Die : *Se connecter à une IP*, port 26900 ;
   - FiveM : F8 puis `connect IP-PUBLIQUE:30120`.

Le guide de chaque serveur (`docs/serveurs/`) détaille ces étapes jeu par jeu.
