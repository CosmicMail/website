#!/usr/bin/env bash
# Runs CosmicMail against the invented mail in mail.py, for screenshots.
#
#   ./screenshots.sh server            start the IMAP server (leave it running)
#   ./screenshots.sh app [APP_REPO]    launch CosmicMail with a separate profile
#
# Everything is kept in ./work: the certificate, and the app's own data, cache and
# config folders. Your real accounts and mail are never read or changed.
set -euo pipefail

here="$(cd "$(dirname "$0")" && pwd)"
work="$here/work"
mkdir -p "$work"

certificate() {
    [[ -f "$work/localhost.pem" ]] && return
    echo "Making a local certificate authority and a certificate for localhost"
    openssl req -x509 -newkey rsa:2048 -nodes -days 3650 -subj "/CN=CosmicMail screenshots CA" \
        -addext "basicConstraints=critical,CA:TRUE" -addext "keyUsage=critical,keyCertSign,cRLSign" \
        -keyout "$work/ca-key.pem" -out "$work/ca.pem" 2>/dev/null
    openssl req -newkey rsa:2048 -nodes -subj "/CN=localhost" \
        -keyout "$work/localhost-key.pem" -out "$work/localhost.csr" 2>/dev/null
    printf 'subjectAltName=DNS:localhost,IP:127.0.0.1\nbasicConstraints=CA:FALSE\nkeyUsage=critical,digitalSignature,keyEncipherment\nextendedKeyUsage=serverAuth\nauthorityKeyIdentifier=keyid\nsubjectKeyIdentifier=hash\n' > "$work/ext.cnf"
    openssl x509 -req -in "$work/localhost.csr" -CA "$work/ca.pem" -CAkey "$work/ca-key.pem" \
        -CAcreateserial -days 3650 -extfile "$work/ext.cnf" -out "$work/localhost.pem" 2>/dev/null
    # The app trusts this CA only when launched by this script, through SSL_CERT_FILE.
    cat /etc/ssl/certs/ca-certificates.crt "$work/ca.pem" > "$work/ca-bundle.pem"
}

case "${1:-}" in
server)
    certificate
    exec python3 -I -u "$here/imap_server.py" --cert "$work/localhost.pem" --key "$work/localhost-key.pem"
    ;;
app)
    certificate
    app="${2:-$here/../../../cosmic-ext-mail}"
    # The app is single-instance: a launch while any copy runs just hands over to it.
    if busctl --user status app.cosmicmail.Mail >/dev/null 2>&1; then
        echo "CosmicMail is already running. Quit it from the tray first, or this launch hands over to it." >&2
        exit 1
    fi
    profile="$work/profile"
    mkdir -p "$profile/data" "$profile/cache" "$profile/config"
    # Keep the desktop's theme, but not CosmicMail's own settings.
    if [[ ! -e "$profile/config/cosmic" ]]; then
        mkdir -p "$profile/config/cosmic"
        for dir in "${XDG_CONFIG_HOME:-$HOME/.config}"/cosmic/*; do
            [[ "$(basename "$dir")" == app.cosmicmail.Mail ]] && continue
            ln -s "$dir" "$profile/config/cosmic/"
        done
    fi
    cd "$app"
    exec systemd-run --user --scope --quiet --collect --unit="app-app.cosmicmail.Mail-screenshots-$$.scope" \
        env SSL_CERT_FILE="$work/ca-bundle.pem" \
        XDG_DATA_HOME="$profile/data" XDG_CACHE_HOME="$profile/cache" XDG_CONFIG_HOME="$profile/config" \
        cargo run --release --locked
    ;;
*)
    sed -n '2,9p' "$0" | sed 's/^# \{0,1\}//'
    exit 1
    ;;
esac
