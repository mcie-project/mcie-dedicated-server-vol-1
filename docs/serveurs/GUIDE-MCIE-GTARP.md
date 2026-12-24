# Guide MCIE GTA RP Manager

Ce guide explique comment monter un serveur **GTA RP** (roleplay) avec **FiveM** sous **Debian 13**, pour **15 joueurs par défaut**. Le serveur se pilote ensuite depuis un navigateur.

![MCIE GTA RP Manager](../artwork/wallpaper-1920x1080.png)

---

## 1. Ce que contient la solution

| Élément | Rôle |
|---|---|
| **ISO MCIE GTA RP Manager** | Installe Debian 13 déjà préparé (français, fuseau horaire ; clavier au choix, AZERTY français par défaut). Avant le partitionnement, elle affiche la configuration requise, demande la base RP (ESX Legacy ou QBCore) et le nombre de joueurs (15 par défaut), puis calcule la RAM nécessaire. |
| **Assistant du premier démarrage** | Il vérifie la RAM et peut créer un fichier d'échange (swap). Il installe ensuite MariaDB, crée la base de données, télécharge FXServer et txAdmin, puis installe le panneau MCIE. |
| **txAdmin** (port 40120) | Panneau officiel de FiveM, fourni avec FXServer. Il installe la base RP (« recette » ESX ou QBCore) et gère les joueurs : console, expulsions, bannissements, annonces, redémarrages planifiés. |
| **Panneau MCIE** (port 7090) | Assistant de démarrage avec le code PIN de txAdmin, réglages du `server.cfg` en français (nombre de joueurs, nom, langue, clé…), ressources (scripts), base de données et sauvegardes, mise à jour de FXServer, journaux, calculateur de RAM. |
| **install.sh** | Installe la même chose sur une Debian 13 déjà en place. Relancé, il met à jour une installation existante. |

---

## 2. Configuration requise

### Minimum et conseillé

| | Minimum | Conseillé |
|---|---|---|
| **Processeur** | 64 bits, 2 cœurs | 4 cœurs à fréquence élevée (FiveM dépend surtout de la vitesse d'un cœur) |
| **Mémoire (RAM)** | voir le calcul ci-dessous | voir le calcul ci-dessous |
| **Disque** | 40 Go | 60 Go ou plus, **SSD** |
| **Réseau** | Connexion Internet | Fibre ; compter quelques Mbit/s de débit montant par joueur |

### Combien de RAM par joueur ?

1. **Le socle** : FXServer, txAdmin, la base RP (ESX ou QBCore) et MariaDB occupent environ **2 Go**. Avec beaucoup de cartes (MLO) et de véhicules ajoutés, comptez **3,5 Go**.
2. **Chaque joueur connecté** ajoute environ **100 à 200 Mo**.
3. **Chaque script ajouté** consomme environ **20 à 30 Mo**.
4. **Debian 13 et le panneau** utilisent environ **1 Go**.
5. Une **marge de 25 %** s'ajoute à la valeur conseillée, qui ne descend jamais sous **4 Go**.

> **Formules utilisées partout (installeur, assistant, panneau) :**
> minimum = socle + joueurs × 0,1 Go + scripts × 0,02 Go + 1 Go
> conseillé = (socle + joueurs × 0,2 Go + scripts × 0,03 Go + 1 Go) × 1,25, avec 4 Go au minimum

### Exemple : 15 joueurs (configuration de base)

| Poste | RAM |
|---|---|
| FXServer + txAdmin + base RP + MariaDB | 2 Go |
| 15 joueurs × 100 à 200 Mo | 1,5 à 3 Go |
| Debian 13 | 1 Go |
| **Minimum pour lancer le serveur** | **4,5 Go** |
| **Conseillé** (+25 %) | **7,5 Go, soit 8 Go de RAM** |

Avec 40 scripts ajoutés et des cartes MLO, il faut **12 Go** pour 15 joueurs.

### Tableau récapitulatif : minimum / RAM conseillée

| Joueurs | Base RP seule | Avec beaucoup de cartes et de véhicules ajoutés |
|---|---|---|
| 8 | 3,8 / **8 Go** | 5,3 / **8 Go** |
| 10 | 4 / **8 Go** | 5,5 / **12 Go** |
| **15** | **4,5 / 8 Go** | 6 / **12 Go** |
| 20 | 5 / **12 Go** | 6,5 / **12 Go** |
| 32 | 6,2 / **12 Go** | 7,7 / **16 Go** |
| 48 | 7,8 / **16 Go** | 9,3 / **24 Go** |
| 64 | 9,4 / **24 Go** | 10,9 / **24 Go** |
| 128 | 15,8 / **48 Go** | 17,3 / **48 Go** |

Le **calculateur** du tableau de bord refait ce calcul avec vos joueurs, vos scripts et votre contenu. Il le compare aussi à la RAM réelle de la machine.

### Nombre de joueurs : 15 par défaut, réglable

- Le serveur est installé pour **15 joueurs**. Pour en changer, ouvrez le panneau MCIE, onglet **Serveur**, champ **Joueurs maximum**, puis cliquez sur **Enregistrer et redémarrer**.
- À partir de **32 joueurs**, FiveM exige **OneSync**. Le panneau l'active automatiquement.
- La clé de licence gratuite permet jusqu'à **48 places**. Au-delà, FiveM demande un abonnement Cfx.re pour le serveur. Le panneau prévient quand vous dépassez 48.

---

## 3. Qui peut se connecter ?

| Plateforme | Peut rejoindre ce serveur ? |
|---|---|
| **PC** avec GTA V pour PC (Steam, Epic Games ou Rockstar Games Launcher) et **FiveM** | ✅ Oui |
| PlayStation, Xbox | ❌ Non : FiveM n'existe que sur PC |

Les joueurs trouvent le serveur dans la liste de FiveM, ou se connectent directement : touche **F8**, puis `connect IP-publique:30120`.

---

## 4. Avant de commencer : la clé de licence (gratuite)

FiveM exige une **clé de licence de serveur** :
1. Allez sur **https://portal.cfx.re** et connectez-vous avec un compte Cfx.re gratuit (forum.cfx.re).
2. Ouvrez **Server Registration Keys**, puis cliquez sur **Generate Key**. Indiquez l'adresse IP publique de votre box.
3. Copiez la clé : vous pouvez la donner à l'assistant du premier démarrage, ou plus tard à txAdmin.

---

## 5. Créer la clé USB et installer

1. Récupérez `mcie-gtarp-manager-2.0.1-debian13-amd64.iso`. Il se trouve dans la page **Releases** du dépôt GitHub, ou vous pouvez le construire vous-même (section 10).
2. Copiez-le sur une clé USB de 2 Go ou plus avec **Rufus** (mode **DD**), balenaEtcher, Ventoy ou `dd`. **Le contenu de la clé sera effacé.**
3. Démarrez le serveur sur la clé (F12, F11, F8 ou Échap selon la carte mère). L'ISO démarre en BIOS comme en UEFI.
4. Choisissez « Installer MCIE GTA RP Manager (graphique) ». Langue et fuseau horaire sont préréglés en français. Clavier : pendant l'installation, la disposition du clavier est demandée avec **Français (AZERTY)** déjà sélectionné : appuyez sur Entrée pour garder l'AZERTY, ou choisissez la disposition du clavier de votre ordinateur (Belge, Suisse romande, Canadien français, QWERTY…). Ce choix est appliqué au système installé, et l'assistant du premier démarrage le vérifie avant de demander les mots de passe (test et changement possibles). Le nom de machine proposé est `mcie-gtarp`.
5. **Réseau : configuration manuelle (obligatoire).** L'installeur ne prend pas d'adresse automatique (DHCP) : il vous demande, l'un après l'autre, l'**adresse IP fixe** du serveur (par exemple `192.168.0.20`), le **masque** (`255.255.255.0` pour un réseau en 192.168.0.x), la **passerelle** (l'adresse de votre box ou de votre routeur, par exemple `192.168.0.254` pour un routeur TP-Link, `192.168.1.254` pour une Freebox seule) et le ou les **serveurs DNS** (l'adresse de la box, ou `1.1.1.1`). Choisissez une adresse **libre et hors de la plage DHCP** du routeur. Un serveur de jeu doit toujours garder la même adresse, sinon les redirections de ports cessent de fonctionner. Si une valeur est fausse, l'installeur ne pourra pas télécharger les paquets : revenez en arrière et corrigez-la. Au premier démarrage, l'assistant affiche la configuration réseau et permet de la **modifier**.
6. **Mots de passe** : l'installeur demande le mot de passe `root`, puis crée votre compte utilisateur.
7. **Écrans MCIE**, avant le partitionnement :
   - **Bienvenue** : configuration matérielle, clé de licence à prévoir, plateformes.
   - **Base RP** : ESX Legacy (la plus répandue sur les serveurs français) ou QBCore.
   - **Nombre de joueurs** : **15** par défaut.
   - **Configuration nécessaire** : détail du calcul de RAM, minimum, valeur conseillée, RAM de votre machine, puis verdict (*OK*, *ATTENTION* ou *INSUFFISANT*).
8. **Partitionnement** : choisissez le disque. « Assisté – utiliser un disque entier » convient. **Le disque est effacé.**
9. Retirez la clé et redémarrez.

## 6. Premier démarrage

L'assistant s'ouvre tout seul sur l'écran de la machine :
1. Il vérifie la connexion Internet.
2. Il fait confirmer le nombre de joueurs et la base RP, et recalcule la RAM.
3. Il propose un **fichier d'échange (swap)** si la RAM est juste.
4. Il demande la **clé de licence** (facultative à cette étape) et le **mot de passe du panneau** (utilisateur `admin`).
5. Il installe **MariaDB**, crée la base `mcie_rp`, télécharge **FXServer + txAdmin** (version recommandée par Cfx.re) et installe le panneau.

## 7. Dernière étape : l'assistant txAdmin (10 minutes, une seule fois)

Depuis un navigateur sur votre réseau, ouvrez le panneau MCIE (`http://IP:7090`), onglet **Démarrage**. Il vous guide pas à pas :
1. Ouvrez **txAdmin** (`http://IP:40120`).
2. Saisissez le **code PIN**, affiché en grand dans l'onglet Démarrage.
3. Cliquez sur **Link Account** pour relier un compte Cfx.re, puis créez le mot de passe administrateur de txAdmin.
4. Choisissez **Popular Recipes**, puis **ESX Legacy** ou **QBCore**, selon votre choix à l'installation.
5. Les identifiants de la base de données sont **déjà remplis**, ainsi que la clé de licence si vous l'avez donnée. Sinon, collez-la.
6. Terminez avec **Save & Run Server**.

Le panneau MCIE règle alors automatiquement **15 joueurs** (ou le nombre choisi), le nom du serveur et la langue française. Vous pouvez tout modifier ensuite dans l'onglet **Serveur**.

---

## 8. Le panneau MCIE

| Onglet | Contenu |
|---|---|
| **Tableau de bord** | État du serveur, boutons Démarrer, Redémarrer et Arrêter. RAM utilisée (FXServer et MariaDB), disque, processeur. Lien vers txAdmin, mise à jour de FXServer (l'ancienne version est gardée), calculateur de RAM. |
| **Démarrage** | Les étapes de l'assistant txAdmin, avec le code PIN et les identifiants de la base de données. |
| **Serveur** | Nom, nom et description du projet, mots-clés, langue, icône. **Joueurs maximum (15 par défaut)**, OneSync, version du jeu imposée, ScriptHook, port. Clé de licence, IP masquée, clé Steam, serveur caché, connexion à la base de données. |
| **Ressources** | Liste des scripts avec leur état (actif, actif par catégorie, inactif). Activation et désactivation, installation d'un script depuis un `.zip` (dans `resources/[mcie]`). |
| **Base de données** | Hôte, base, utilisateur, mot de passe, chaîne oxmysql. Sauvegarde en un clic et téléchargement des sauvegardes (20 conservées). |
| **Fichier server.cfg** | Édition directe. Une copie est faite avant chaque enregistrement (40 conservées) et vous pouvez la restaurer. |
| **Journaux** | Service système, txAdmin, mise à jour de FXServer. |

**Bon à savoir**
- Le panneau ne modifie que les lignes concernées : commentaires et réglages inconnus du `server.cfg` sont conservés.
- Les changements s'appliquent au redémarrage : cliquez sur **« Enregistrer et redémarrer »**.
- Gérez les joueurs (expulsions, bannissements, annonces, console) dans **txAdmin**.
- Le panneau fonctionne aussi **hors ligne** : ouvrez `panel/index.html` dans un navigateur pour préparer un `server.cfg` (Importer, puis Exporter).

---

## 9. Réseau : ports à ouvrir

| Port | Protocole | Rôle | À rediriger sur la box ? |
|---|---|---|---|
| 30120 | TCP et UDP | Jeu (FiveM) | ✅ Oui |
| 40120 | TCP | txAdmin | ❌ Non, réseau local ou VPN |
| 7090 | TCP | Panneau MCIE | ❌ Non, réseau local ou VPN |
| 3306 | TCP | MariaDB | ❌ Non (accessible depuis la machine seulement) |

Donnez une **adresse IP fixe** au serveur (bail DHCP réservé). Si un routeur se trouve derrière la box (double NAT), redirigez le port sur la box **et** sur le routeur.

---

## 10. Installer sans l'ISO / construire l'ISO

**Sur une Debian 13 existante** (fichier `mcie-gtarp-manager-2.0.1-debian13.zip` de la Release) :
```bash
unzip mcie-gtarp-manager-2.0.1-debian13.zip && cd mcie-gtarp-manager-2.0.1
sudo sh install.sh --with-server --players 15 --framework esx --start
# ajoutez --license cfxk_… pour préremplir la clé dans txAdmin
```
Relancer `sudo sh install.sh` plus tard **met à jour** le panneau. La configuration, les mots de passe, la base de données et les sauvegardes sont conservés.

**Construire l'ISO** (sur Debian, Ubuntu ou WSL) :
```bash
sudo apt-get install xorriso cpio gzip curl
bash iso/construire-iso.sh debian-13.X.0-amd64-netinst.iso   # ou sans argument : téléchargement automatique
```
GitHub la construit aussi à chaque étiquette `v*` et la joint à la Release. Pour publier : `publier/publier-github.bat` (Windows) ou `publier/publier-github.sh` (Linux). Mode d'emploi : `publier/LISEZ-MOI.md`.

## 11. Emplacements et commandes utiles

| Quoi | Où |
|---|---|
| FXServer (artefacts) | `/home/fivem/fxserver` (ancienne version après mise à jour : `fxserver.ancien`) |
| txAdmin et serveur déployé | `/home/fivem/txData` (le `server.cfg` est dans le dossier `…base/`) |
| Identifiants de la base de données | `/etc/mcie-gtarp/db.conf` |
| Panneau | `/opt/mcie-gtarp-manager`, `/etc/mcie-gtarp`, `/var/lib/mcie-gtarp` |
| Sauvegardes de la base de données | `/var/lib/mcie-gtarp/db-backups` |

```bash
sudo systemctl status mcie-fivem          # FXServer + txAdmin
sudo systemctl status mcie-gtarp-panel    # panneau MCIE
sudo journalctl -u mcie-fivem -f          # journal en direct (code PIN de txAdmin au premier démarrage)
sudo -u fivem MCIE_GTARP_CONF=/etc/mcie-gtarp/panel.json MCIE_GTARP_DATA=/var/lib/mcie-gtarp \
     python3 /opt/mcie-gtarp-manager/app.py --set-password   # changer le mot de passe du panneau
```

## 12. Dépannage

| Problème | Solution |
|---|---|
| « This server does not have a license key » | Mettez la clé dans l'onglet Serveur (`sv_licenseKey`), puis Enregistrer et redémarrer. |
| Le serveur n'apparaît pas dans la liste | Vérifiez la redirection de 30120 en TCP **et** UDP, et que « Serveur caché » est décoché. Attendez quelques minutes. |
| Impossible de dépasser 48 joueurs | FiveM demande un abonnement Cfx.re au-delà de 48 places. |
| Pas de code PIN dans l'onglet Démarrage | Démarrez le serveur (Tableau de bord), attendez 30 secondes, puis regardez l'onglet Journaux. |
| Erreurs de base de données au démarrage | Onglet Base de données : vérifiez les identifiants. Ils doivent correspondre à `mysql_connection_string` dans l'onglet Serveur. |
| Le serveur rame | Vérifiez la RAM dans le tableau de bord et le calculateur. Retirez les scripts inutiles et préférez un processeur rapide. |

### Réglages, personnages, réseau local et clavier (version 2.0.1)

- **Réglages perdus au redémarrage ?** Depuis la 2.0.1, ce que vous enregistrez dans le panneau est réappliqué dans `server.cfg` avant chaque démarrage. Faites donc vos changements **dans le panneau** : une modification faite ailleurs (éditeur de txAdmin) sur une ligne déjà réglée dans le panneau est remplacée par la valeur du panneau.
- **Un nouveau personnage à chaque partie ?** Avant chaque arrêt, les joueurs sont déconnectés proprement pour que ESX ou QBCore enregistrent leur personnage dans MariaDB. Arrêtez et redémarrez toujours par le panneau, le portail ou txAdmin (jamais en coupant la machine). Gardez des sauvegardes de la base (onglet Base de données).
- **Réseau local :** dans FiveM, touche **F8** puis `connect IP_DU_SERVEUR:30120` (l'adresse exacte est affichée dans le tableau de bord, ligne « Réseau local (LAN) »).
- **Clavier en QWERTY après un redémarrage ?** Le service `mcie-clavier` réapplique la disposition choisie à chaque démarrage. Pour la changer : `sudo dpkg-reconfigure keyboard-configuration` puis `sudo systemctl restart mcie-clavier`. Les touches **dans le jeu** (F1, F2, M…) sont définies par les scripts RP et enregistrées sur le PC de chaque joueur (FiveM › Paramètres › Raccourcis).
- **Message Steam au démarrage** (`steam_webApiKey`) : `set steam_webApiKey none` est ajouté automatiquement au `server.cfg`. Les personnages restent liés à la licence du joueur (identifiant `license`), pas à Steam.

## 13. Le serveur n'apparaît pas, apparaît en double ou « délai dépassé » en ligne

**Le nom ou le nombre de joueurs n'est pas celui du panneau.** Utilisez **« Enregistrer et redémarrer »**. Si vous cliquez seulement sur « Enregistrer » pendant que le serveur tourne, les réglages sont appliqués au **prochain démarrage**. Depuis la version de décembre 2026, le panneau les réapplique automatiquement juste avant chaque démarrage : le titre affiché par la liste FiveM (sv_projectName) suit le nom du serveur.

**Le serveur apparaît deux fois dans la liste LAN.** Vérifiez que la machine n'a qu'une adresse IP sur le réseau local, avec une réservation DHCP sur le routeur.

**« Délai dépassé » en se connectant en ligne.** Dans presque tous les cas, le problème vient du réseau, pas du serveur :

1. **Le serveur est-il démarré ?** Regardez le tableau de bord du panneau (port 7090) : l'état doit être « en marche » et le journal ne doit pas montrer d'erreur. Dans txAdmin (port 40120), le serveur doit être « Online ».
2. **Testez d'abord sur le réseau local**, avec l'adresse locale du serveur (par exemple 192.168.0.x). Si cela fonctionne en local, le serveur va bien et le problème vient des redirections de ports.
3. **Ne testez pas l'adresse publique depuis votre propre réseau.** Beaucoup de box ne savent pas renvoyer vers l'intérieur une connexion faite à leur propre adresse publique (« NAT loopback » ou « hairpinning »). Le résultat est un « délai dépassé » alors que tout fonctionne. Testez depuis l'extérieur : un ami, ou votre PC en partage de connexion 4G ou 5G.
4. **Redirigez les ports** 30120/TCP et 30120/UDP vers l'adresse locale du serveur.
   - **Double routeur (Freebox + routeur TP-Link) :** il faut deux redirections. Sur la **Freebox**, redirigez ces ports vers l'**adresse WAN du TP-Link** ; une autre solution est de mettre le TP-Link en DMZ de la Freebox. Sur le **TP-Link** (192.168.0.254), dans *Transfert NAT › Serveurs virtuels*, redirigez les mêmes ports vers l'**adresse locale du serveur**.
   - Donnez au serveur une **adresse fixe** : réservation DHCP sur le TP-Link.
5. **Freebox en IP partagée (« IPv4 full-stack » désactivé) :** les redirections de ports ne fonctionnent pas. Dans l'espace abonné Free, demandez une **IPv4 fullstack** (gratuit), puis redémarrez la Freebox.
6. **Connexion directe :** dans FiveM, touche F8 puis `connect IP-PUBLIQUE:30120`.
7. **Pare-feu :** Debian n'en installe pas par défaut. Si vous en avez ajouté un, ouvrez les mêmes ports.

Le portail de MCIE Dedicated Server Volume 1 (port 6090) affiche un **diagnostic réseau** : adresse locale, adresse publique et ports réellement ouverts par chaque serveur.
