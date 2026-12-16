#!/usr/bin/env bash
# Deploy Solitair ERP to production over SSH + rsync.
# - Never uploads local .env (server keeps its own secrets and PostgreSQL settings).
# - Syncs code only. The live database is PostgreSQL on the server.
# - migrate runs against that PostgreSQL database. SQLite is not uploaded.
#
# Usage:
#   export DEPLOY_HOST=root@178.105.89.41
#   export DEPLOY_PATH=/var/www/solitair
#   export DEPLOY_SSH_OPTS='-i ~/.ssh/your_key -o IdentitiesOnly=yes'
#   export RSYNC_RSH="ssh ${DEPLOY_SSH_OPTS}"
#   ./scripts/deploy_production.sh
#
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
HOST="${DEPLOY_HOST:-root@178.105.89.41}"
REMOTE="${DEPLOY_PATH:-/var/www/solitair}"
SSH_OPTS="${DEPLOY_SSH_OPTS:--o StrictHostKeyChecking=accept-new}"
RSYNC_SSH="${RSYNC_RSH:-ssh ${SSH_OPTS}}"
WITH_MEDIA=false

for arg in "$@"; do
  case "$arg" in
    --with-db)
      echo "Refusing --with-db. Production uses PostgreSQL from the server .env, not SQLite." >&2
      exit 1
      ;;
    --with-media) WITH_MEDIA=true ;;
    -h|--help)
      echo "Usage: $0 [--with-media]"
      echo "  DEPLOY_HOST (default root@178.105.89.41)  DEPLOY_PATH (default /var/www/solitair)"
      echo "  Git repo: https://github.com/gearupae/solitair-erp.git"
      echo "  Live database is PostgreSQL. This script never uploads SQLite or replaces .env."
      echo "  --with-media  Sync erp_project/media/ to server"
      exit 0
      ;;
  esac
done

RSYNC_EXCLUDES=(
  -e "${RSYNC_SSH}"
  --archive
  --delete
  --exclude '.git'
  --exclude 'venv'
  --exclude '__pycache__'
  --exclude '*.pyc'
  --exclude '.DS_Store'
  --exclude 'backups'
  --exclude 'erp_project/.env'
  --exclude '.env'
  --exclude 'media'
  --exclude 'staticfiles'
  --exclude 'erp_project/staticfiles'
  --exclude 'erp_project/db.sqlite3'
)

echo "==> Rsync to ${HOST}:${REMOTE}"
echo "    with-media: ${WITH_MEDIA}"
echo "    Database: PostgreSQL from the server .env (migrate only, no SQLite upload)"
echo "    NEVER overwrites: erp_project/.env, .env, venv/, staticfiles/, db.sqlite3"
rsync "${RSYNC_EXCLUDES[@]}" "${ROOT}/" "${HOST}:${REMOTE}/"

if [[ "$WITH_MEDIA" == true ]]; then
  echo "==> Rsync media/"
  rsync -e "${RSYNC_SSH}" --archive "${ROOT}/erp_project/media/" "${HOST}:${REMOTE}/erp_project/media/"
fi

echo "==> Remote: migrate, collectstatic, restart (pip: always)"
ssh ${SSH_OPTS} "$HOST" bash -s << EOF
set -euo pipefail
APP="${REMOTE}"

[[ -f "\${APP}/venv/bin/activate" ]] || { echo "Missing venv at \${APP}/venv"; exit 1; }
grep -q '^DB_ENGINE=postgresql$' "\${APP}/erp_project/.env" || { echo "Server .env is not DB_ENGINE=postgresql. Refusing to migrate."; exit 1; }

chown -R www-data:www-data "\${APP}"
if ! command -v tesseract >/dev/null 2>&1; then
  apt-get update -qq && apt-get install -y -qq tesseract-ocr tesseract-ocr-eng || echo "WARN: tesseract install failed"
fi
cd "\${APP}"
source venv/bin/activate
pip install -q -r requirements.txt || echo "WARN: pip install failed; continuing with existing venv"
cd "\${APP}/erp_project"
python manage.py migrate --no-input
python manage.py collectstatic --no-input --clear
systemctl restart gunicorn
if [[ -f "\${APP}/scripts/nginx/solitair.conf" ]]; then
  cp "\${APP}/scripts/nginx/solitair.conf" /etc/nginx/sites-enabled/solitair
  nginx -t && systemctl reload nginx
fi
sleep 1
systemctl is-active gunicorn
EOF

echo "==> Done."
