# Home Server

A self-hosted Linux server on a repurposed 2012 laptop, running modded Minecraft for friends behind my own domain. Everything is configuration as code: each service is a Docker Compose project, secrets stay out of Git, and every problem I hit is written up in an [incident log](docs/incidents.md).

**Hardware:** dual-core laptop CPU (4 threads) · 8 GB RAM · SSD · Ubuntu Server 24.04

## What runs on it

| Service | What it does | Config |
|---|---|---|
| **Minecraft "Explore"** | Fabric 26.3 exploration server: 17 terrain/structure mods, 9 performance mods. All server-side, so friends join with plain Minecraft. | [`services/minecraft-explore`](services/minecraft-explore/docker-compose.yml) |
| **Minecraft "Kain"** | Original Fabric 1.21.1 world, kept but stopped | [`services/minecraft-kain`](services/minecraft-kain/docker-compose.yml) |
| **Cloudflare DDNS** | Keeps `mc.<domain>` pointed at the home IP; hardened (non-root, read-only, no capabilities) | [`services/cloudflare-ddns`](services/cloudflare-ddns/docker-compose.yml) |

## Architecture

```mermaid
flowchart LR
    players(["Players"]) -- "mc.example.com" --> dns["Cloudflare DNS<br/>DNS-only A record"]
    players -- "TCP 25565" --> router["Home router<br/>one port forward"]
    router --> mc["Minecraft<br/>(Docker)"]
    ddns["DDNS updater<br/>(Docker)"] -- "scoped API token" --> dns
    admin(["Admin"]) -- "SSH, LAN only" --> mc
```

## Highlights

- **Networking.** Diagnosed Ethernet disappearing after every reboot (cloud-init regenerating netplan). Moved to a self-owned netplan config with Ethernet preferred and Wi-Fi as a fallback route, applied safely with `netplan try`.
- **Security, verified rather than assumed.** One forwarded port; SSH, RCON and the router admin UI confirmed unreachable from outside; least-privilege Cloudflare API token; secrets in `chmod 600` `.env` files. See [docs/security.md](docs/security.md).
- **Container platform.** Migrated from Ubuntu's Docker snap to Docker CE after the snap's AppArmor confinement blocked a hardened container. Inventoried containers and volumes first, so no data was lost.
- **Performance on weak hardware.** Memory budgeted per service, server-side optimization mods, and world pre-generation inside a world border so the dual-core CPU never generates terrain while people are playing.
- **Tooling.** [`scripts/check_mod_compat.py`](scripts/check_mod_compat.py) checks every mod in a Compose file against the Modrinth API for a target Minecraft version before an upgrade.

## Repository layout

```
.
├── services/                  # one Docker Compose project per folder
│   ├── minecraft-explore/     #   docker-compose.yml + .env.example
│   ├── minecraft-kain/
│   └── cloudflare-ddns/
├── host/                      # OS-level config installed on the server
│   ├── netplan/
│   └── cloud-init/
├── scripts/
│   └── check_mod_compat.py
└── docs/
    ├── security.md
    ├── incidents.md           # problems, root causes, fixes
    └── runbook.md             # day-to-day operations
```

World data, backups and `.env` files live only on the server and are excluded by [`.gitignore`](.gitignore).

## Quick start

On the server, for any service:

```bash
cd services/minecraft-explore
cp .env.example .env && nano .env    # fill in real values
chmod 600 .env
docker compose up -d
```

Check mod compatibility before an upgrade (Python 3.10+, standard library only):

```bash
python scripts/check_mod_compat.py services/minecraft-explore/docker-compose.yml --version 26.4
```

## Roadmap

- [ ] Automated world backups (`itzg/mc-backup` sidecar) plus an off-machine copy
- [ ] Memory and swap tuning under load (`vm.swappiness`, heap sizing), see [incident 9](docs/incidents.md#9-swap-usage-under-load-open)
- [ ] SSH key-only authentication
- [ ] Cloudflare Tunnel to host personal web projects without opening more ports
- [ ] Move the Kain server to the same per-service layout as the others
