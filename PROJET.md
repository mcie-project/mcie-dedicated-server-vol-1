# MCIE Dedicated Server Volume 1 — présentation du projet

## Le but
Héberger soi-même plusieurs serveurs de jeu sur une seule machine Debian 13, sans être expert de Linux. Une ISO installe tout. Un portail en français (port 6090) permet ensuite de piloter chaque serveur séparément.

## Les serveurs du volume 1
| Serveur | Projet d'origine | Version incluse |
|---|---|---|
| ARK: Survival Evolved | [mcie-ark-server-manager](https://github.com/mcie-project/mcie-ark-server-manager) | 1.0.6 |
| 7 Days to Die | [mcie-7d2d-manager](https://github.com/mcie-project/mcie-7d2d-manager) | 1.0.6 |
| GTA RP (FiveM) | [mcie-gtarp-manager](https://github.com/mcie-project/mcie-gtarp-manager) | 1.0.4 |

## Les briques
| Brique | Rôle |
|---|---|
| ISO Debian 13 | netinst officielle, préconfiguration et écrans MCIE : choix des serveurs, joueurs (20 par défaut), configuration pour les faire tourner en même temps |
| Assistant du premier démarrage | clavier, swap si besoin, clé FiveM (facultative), mot de passe commun, installation des serveurs choisis |
| `install.sh` commun | lance l'installeur de chaque serveur ; une erreur sur un serveur n'empêche pas l'installation des autres ; installe le portail |
| Portail (6090) | état, mémoire, démarrage, arrêt et démarrage automatique de chaque serveur ; calculateur ; ports |
| Panneaux (9090, 8090, 7090) | réglages détaillés de chaque jeu |

## Indépendance des serveurs
Chaque jeu a son compte système, son service systemd, ses ports et son panneau. Ils peuvent tourner ensemble ou l'un après l'autre. Un serveur arrêté ne consomme pas de mémoire.

## Le calcul de la configuration
Les besoins des serveurs choisis s'additionnent : socle de chaque jeu, plus la consommation par joueur. Debian n'est compté qu'une fois. La valeur conseillée ajoute 25 % de marge. Pour 20 joueurs sur chaque serveur et les trois en même temps : 19,5 Go minimum, 32 Go conseillés. Détails : [guide, section 2](docs/GUIDE-MCIE-DEDICATED-SERVER-VOL-1.md#2-configuration-requise).
