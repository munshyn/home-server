# Security

The server sits on a home network and is reachable from the internet on one port. The goal is to keep that exposure minimal and to verify each control rather than assume it.

## Exposure

Verified with `sudo ss -tlnp` on the server and from an external network (phone on mobile data).

| Port | Listener | Reachable from | Status |
|---|---|---|---|
| 25565/tcp | Minecraft (`docker-proxy`) | Internet, via router port forward | Intended |
| 22/tcp | sshd | LAN only (not forwarded) | Intended |
| 25575/tcp | RCON | Inside the container network only (not published) | Intended |
| 53 | systemd-resolved | Loopback only (127.0.0.53/54) | Intended |
| 80/443 | Router admin UI | LAN only. From outside, the connection times out. | Verified |

## Controls

| Area | Control |
|---|---|
| **Router** | Single port forward (25565 → server). No DMZ. Remote management off: verified by loading the public address from an outside network (timeout, no admin page). |
| **Minecraft access** | `online-mode=true` (Mojang verifies account ownership), `enforce-secure-profile=true`, whitelist enabled **and** enforced. Player names live in `.env`, not in Git. |
| **Remote console** | RCON is not published; it is used only from inside the host (`docker exec … rcon-cli`). |
| **Secrets** | Every secret is in a per-service `.env` file (`chmod 600`) that Git ignores; Compose files reference them as `${VAR}`. Each `.env.example` documents the required variables without real values. |
| **Cloudflare token** | Least privilege: created from the "Edit zone DNS" template and limited to one zone. If it leaked, it could edit DNS records for that domain and nothing else (no billing, no account settings). |
| **Container hardening** | The DDNS updater runs as uid 1000 (not root), with a read-only root filesystem, all Linux capabilities dropped, and `no-new-privileges`. |
| **Docker group** | Membership in the `docker` group is root-equivalent; only the single admin account is a member. |
| **OS patching** | `unattended-upgrades` installs Ubuntu security updates automatically. |

## Known risks and trade-offs

| Risk | Assessment | Mitigation options |
|---|---|---|
| **Public IP visible** through the DNS-only record | Reveals approximate city and ISP, not a street address. Only 25565 answers. Main realistic threat is a DDoS against the home connection. | Small whitelisted server, so low priority. If needed: move players to **Tailscale** (no port forward at all), or front the server with TCPShield / playit.gg. |
| **Backups on the same disk** as the world | Protects against griefing and corruption, not disk failure or theft | Planned: automated `itzg/mc-backup` sidecar, then an off-machine copy with rclone. |
| **Alpha-labelled mods** (C2ME, ScalableLux) | No stable build exists for 26.3. C2ME ran stably on the previous server. | Pinned per mod with `:alpha` so all other mods stay on releases. First to remove if chunk errors appear. |

## Planned

- SSH: key-only authentication (`PasswordAuthentication no`, `PermitRootLogin no`)
- Automated backups plus an off-site copy
- Change the router's default admin password and keep its firmware updated
