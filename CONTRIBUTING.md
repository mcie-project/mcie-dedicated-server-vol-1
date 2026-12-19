# Contribuer à MCIE Dedicated Server Volume 1

- Signalez un problème dans les [Issues](https://github.com/mcie-project/mcie-dedicated-server-vol-1/issues). Indiquez :
  - le ou les serveurs concernés ;
  - la RAM et le nombre de cœurs de la machine ;
  - le journal, `/var/log/mcie-ds-install.log` ou `sudo journalctl -u <service> -n 200`.
- Proposez une amélioration par une *pull request* : un sujet par demande, textes en français.
- Les serveurs viennent des projets MCIE ARK Server Manager, MCIE 7D2D Manager et MCIE GTA RP Manager (`mcie-dedicated-server-vol-1/serveurs/`). Une correction d'un serveur se fait aussi dans son dépôt d'origine.
- Vérifications avant d'envoyer :
  - `bash -n mcie-dedicated-server-vol-1/install.sh iso/construire-iso.sh` ;
  - `python3 -m py_compile mcie-dedicated-server-vol-1/portail/app.py` ;
  - une construction d'ISO.
