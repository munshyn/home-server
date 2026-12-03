# Runbook

Day-to-day operations. Run from the service's folder on the server unless noted.

## Start, stop, logs

```bash
docker compose up -d          # create or update containers to match the Compose file
docker compose down           # stop and remove containers (bind-mounted data is untouched)
docker compose logs -f        # follow logs; Ctrl+C stops watching, not the server
docker compose ps             # state and health of this project's containers
```

Only one Minecraft server can bind port 25565. To switch worlds, run `down` in one folder, then `up -d` in the other.

## Server console

```bash
docker exec -it explore-mc rcon-cli        # interactive console (no leading "/")
docker exec explore-mc rcon-cli list       # one-off command
```

## Add a player

1. Add the username to `WHITELIST` (and `OPS` for admins) in `.env`.
2. `docker compose up -d` to apply.

## Pre-generate terrain

Pre-generating removes the biggest source of lag on this CPU. Run it overnight.

```
worldborder center 0 0
worldborder set 6000
chunky worldborder
chunky start
```

Progress appears in the logs as chunks per second (`cps`) and an ETA. To grow the world later, raise the border, then run `chunky worldborder` and `chunky start` again.

## Upgrade Minecraft

1. Check mods first, from your PC:
   ```bash
   python scripts/check_mod_compat.py services/minecraft-explore/docker-compose.yml --version <new>
   ```
2. Back up the world (see below).
3. Change `VERSION` (and the Java image tag if the new version needs it).
4. `docker compose pull && docker compose up -d`, then watch the logs.

The checker reads only `MODRINTH_PROJECTS`. Mods pinned by URL in `MODS` (as on the Kain server) must be checked by hand.

## Manual backup and restore

```bash
docker compose stop
sudo cp -a data ../explore-backup-$(date +%F)
docker compose start
```

Restore: `docker compose down`, move the broken `data` aside, copy the backup in as `data`, then `docker compose up -d`.

## Performance checks

| Command | Shows | Healthy |
|---|---|---|
| `docker exec explore-mc rcon-cli spark tps` | TPS and tick time (MSPT) | 20 TPS; median MSPT under 50 ms, ideally under 30 |
| `docker exec explore-mc rcon-cli spark health` | TPS, heap use, disk | Heap well below `MEMORY` |
| `spark profiler start` / `stop` | Where tick time goes (link to a report) | Run during the lag, 3 to 5 minutes |
| `docker stats --no-stream` | Container CPU (out of 400%) and RAM | CPU not pinned at 400% outside pre-generation |
| `vmstat 1 10` | Swap activity (`si`/`so`) | Mostly 0 |
| `sensors` | CPU core temperatures | Under ~85 °C under load |

## Networking

- Netplan changes: `sudo netplan try` (reverts after 120 s unless confirmed).
- Check what's listening: `sudo ss -tlnp`.
- Check DNS from Windows: `nslookup mc.example.com`.
