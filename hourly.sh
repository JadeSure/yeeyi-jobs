#!/bin/sh
# Refresh the map data and push it so Vercel redeploys. GitHub Actions sends alerts.
set -u
cd "$(dirname "$0")" || exit 1

python3 build_map.py --no-report || exit 1
git add public/jobs.json geocode.json details_cache.json renewals.json
if ! git diff --cached --quiet; then
  git commit -q -m "data: hourly refresh" && git push -q origin main >&2 || echo "（地图数据推送失败，下小时重试）"
fi
