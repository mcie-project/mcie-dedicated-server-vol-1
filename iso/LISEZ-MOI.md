# iso/ — l'ISO MCIE Dedicated Server Volume 1

| Fichier | Rôle |
|---|---|
| `construire-iso.sh` | construit `dist/mcie-dedicated-server-vol-1-<version>-debian13-amd64.iso` à partir de la netinst Debian 13 officielle |
| `preseed.cfg` | préconfiguration de l'installeur (langue, clavier, fuseau, miroir, logiciels, copie de la solution) |
| `mcie/mcie-ask.sh`, `mcie/mcie.templates` | écrans MCIE avant le partitionnement : serveurs à installer, joueurs (20 par défaut), configuration pour les faire tourner en même temps |
| `mcie/mcie-firstboot.sh`, `mcie/mcie-firstboot.service` | assistant du premier démarrage |
| `mcie/theme/` | images des menus de démarrage |

```
sudo apt-get install xorriso cpio gzip curl
bash iso/construire-iso.sh debian-13.X.0-amd64-netinst.iso
```
Trois méthodes d'assemblage sont essayées dans l'ordre ; l'ISO n'est gardée que si elle contient bien les 2 images de démarrage (BIOS et UEFI). Journal : `dist/*.iso.log`.
