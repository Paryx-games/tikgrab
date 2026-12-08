# TikGrab

A small self-hosted TikTok video downloader built with FastAPI and yt-dlp. Paste a video URL, choose an available format, preview it in your browser, and download it.

## Features

- Simple browser interface
- Lists available H.264 and HEVC video formats
- In-browser video preview
- Download selected video format
- Docker Compose deployment
- Multi-platform container images for AMD64 and ARM64

## Quick start

Requirements: Docker Engine and the Docker Compose plugin.

Once the GHCR image has been published and made public, run:

```bash
docker compose up -d
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000).

To update to the latest published image:

```bash
docker compose pull
docker compose up -d
```

To build from the source code instead:

```bash
docker compose up -d --build
```

## Container image

The image is published to [GitHub Container Registry](https://github.com/Paryx-games/tikgrab/pkgs/container/tikgrab):

```text
ghcr.io/paryx-games/tikgrab:latest
```

Pull it directly:

```bash
docker pull ghcr.io/paryx-games/tikgrab:latest
```

The publishing workflow runs on pushes to `main` and version tags matching `v*`. It builds both `linux/amd64` and `linux/arm64` images. Pull requests build the image for validation but do not publish it.

Available tags:

- `latest`: latest build from the default branch
- `main`: latest build from the main branch
- `0.1.0`: exact version when a `v0.1.0` Git tag is pushed
- `0.1`: latest patch release in the `0.1` minor series
- `sha-<commit>`: immutable commit-specific build

### Making the image public

New GHCR packages are private by default. After the first successful publish, open the package under your GitHub profile, select **Package settings**, and change its visibility to **Public** if you want anyone to pull it without signing in.

**Important:** GitHub does not let you switch a package back to private after making it public. Check the package settings carefully before confirming.

## Configuration

Compose binds the service to loopback by default, so it is not directly exposed to the network.

| Variable | Default | Purpose |
| --- | --- | --- |
| `TIKGRAB_IMAGE` | `ghcr.io/paryx-games/tikgrab:latest` | Image reference |
| `TIKGRAB_BIND_IP` | `127.0.0.1` | Host interface to bind |
| `TIKGRAB_PORT` | `8000` | Host port |

For example, to use port 8080 on localhost:

```bash
TIKGRAB_PORT=8080 docker compose up -d
```

For LAN access, set `TIKGRAB_BIND_IP=0.0.0.0` and configure your firewall appropriately. Do not expose the port directly to the public internet without suitable access controls.

For Cloudflare Tunnel running on the same host, keep the default loopback binding and point the tunnel's HTTP service to `http://127.0.0.1:8000`.

## Management

```bash
docker compose logs -f       # Follow logs
docker compose ps            # Show status
docker compose restart       # Restart
docker compose down          # Stop and remove the container
```

## Security and usage

- The web interface has no built-in user authentication. Anyone who can reach it can submit download requests.
- Keep it behind an access-control layer or apply appropriate rate limits before exposing it publicly.
- The container runs as a non-root user, uses a read-only root filesystem, drops Linux capabilities, and has CPU, memory, process, and temporary-filesystem limits.
- Downloads are temporary. They are not stored in a persistent volume and are lost when the container is recreated.
- Only download content you own or have permission to download, and respect applicable laws and the platform's terms.

## Development

The project uses `uv`:

```bash
uv sync --frozen
uv run uvicorn main:app --host 127.0.0.1 --port 8000
```

## License

TikGrab is licensed under the [MIT License](LICENSE). You may use, modify, and distribute it under the terms of that license.
