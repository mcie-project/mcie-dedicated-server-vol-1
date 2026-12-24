#!/bin/sh
# MCIE — applique à CHAQUE démarrage la disposition de clavier choisie à l'installation
# (/etc/default/keyboard, AZERTY français par défaut) sur toutes les consoles
# (ACTIVE_CONSOLES de /etc/default/console-setup). Le clavier reste ainsi toujours le même,
# même après une mise à jour ou un redémarrage. Pour changer : sudo dpkg-reconfigure keyboard-configuration
[ -f /etc/default/keyboard ] || exit 0
. /etc/default/keyboard
[ -n "${XKBLAYOUT:-}" ] || exit 0
setupcon --force --save >/dev/null 2>&1 || setupcon --force >/dev/null 2>&1 || true
exit 0
