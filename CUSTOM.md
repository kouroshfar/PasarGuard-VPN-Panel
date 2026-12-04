# Custom PasarGuard build

This fork runs upstream [PasarGuard/panel](https://github.com/PasarGuard/panel) with our own changes.

## Branches and tags

| Branch / tag | What it is |
|---|---|
| `main` | Exact mirror of upstream `main`. Never commit here; use GitHub's **Sync fork**. |
| `production` | An upstream release tag plus our commits. The server runs only this. |
| `feature/*` | One branch per customization, based on `production`. |
| `vX.Y.Z-custom.N` | A deployed build: upstream `vX.Y.Z` plus our commits, build N. |

Our commits on top of upstream (`git log <upstream-tag>..production`):
- **Site limits**: per-user daily quota per site group, then throttled speed (`app/core/site_limits.py`, `limiter/`).
- **Migration merge**: `7c4f2a9e1d05` joins our migration branch with upstream's. Keep it as is.

## Server layout

| Path | What |
|---|---|
| `/opt/pasarguard-fork` | Clone of this repo (`origin` = this fork, `upstream` = PasarGuard). |
| `/opt/pasarguard` | Panel compose + `.env` (see `deploy/panel`). Image `pasarguard-custom:<tag>`. |
| `/opt/pg-node` | Node compose (see `deploy/node`). Stock `pasarguard/node` image, runs Xray. |
| `/var/lib/pasarguard` | Panel SQLite database. |
| `pg-site-limiter.service` | Throttling SOCKS5 proxy, built from `limiter/`. |
| `/root/backups/<date>-*` | Database and config backups taken before upgrades. |

## Upgrading the panel to a new upstream release

```bash
cd /opt/pasarguard-fork
git fetch upstream --tags && git fetch origin
OLD=v5.6.0   # upstream tag production is based on now
NEW=v5.7.0   # upstream tag to move to
git switch -c upgrade/$NEW $NEW
git cherry-pick $OLD..production   # replay our commits
# Resolve conflicts, then check for a single migration head:
#   uv run alembic heads   -> if there are two, add an empty merge revision
#   (never move a migration that is already applied on the live database)
```

Build and test (in a worktree, so the live tree is untouched):

```bash
git worktree add /opt/pg-build-$NEW upgrade/$NEW && cd /opt/pg-build-$NEW
docker run --rm -v $PWD:/src -w /src/dashboard oven/bun:1.3 \
  sh -c "bun install --frozen-lockfile && VITE_BASE_API=/ bun run build && cp build/index.html build/404.html"
docker run --rm -v $PWD:/src -w /src -e UV_PROJECT_ENVIRONMENT=/tmp/venv ghcr.io/astral-sh/uv:python3.14-bookworm-slim \
  sh -c "uv sync --frozen && uv run pytest -q tests/test_site_limits.py"
docker build -t pasarguard-custom:$NEW-custom.1 .
```

Deploy:

```bash
B=/root/backups/$(date +%F)-pre-$NEW && mkdir -p $B
sqlite3 /var/lib/pasarguard/db.sqlite3 ".backup $B/db.sqlite3"   # or Python's sqlite3 backup
cd /opt/pasarguard && sed -i "s/^PANEL_IMAGE_TAG=.*/PANEL_IMAGE_TAG=$NEW-custom.1/" .env && docker compose up -d
docker compose logs -f --tail=100     # migrations run on start
```

Then point `production` at the new branch, tag it, and push:

```bash
git switch production && git reset --hard upgrade/$NEW
git tag -a $NEW-custom.1 -m "Deployed $(date +%F)"
git push --force-with-lease origin production && git push origin $NEW-custom.1
```

**Rollback:** restore the database from the backup, set `PANEL_IMAGE_TAG` back to the previous tag, `docker compose up -d`.

## Updating the Xray core

Xray ships inside the stock `pasarguard/node` image, so it doesn't touch our changes.
**Policy:** we only take Xray updates that come with a PasarGuard node release; we don't install Xray binaries ourselves.
When a new node release ships, update the node:

```bash
cd /opt/pg-node && docker compose pull && docker compose up -d   # users reconnect after a few seconds
docker exec pg-node-node-1 xray version
```

Before pulling, tag the current image (`docker tag pasarguard/node:latest pasarguard/node:pre-$(date +%F)`) so you can set `NODE_IMAGE_TAG` back to it.
