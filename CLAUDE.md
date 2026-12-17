# Pi Dashboard

A dashboard for a Raspberry Pi: live and historical system metrics, Docker container management, and notes.
FastAPI backend with a Next.js frontend, exported as static files and served by the backend.

The server extends `TemplateServer` from [python-template-server](https://github.com/javidahmed64592/python-template-server), which provides configuration, middleware, rate limiting, logging and static files. Change shared behaviour there, then run `uv lock --upgrade-package python-template-server` here.

## Layout

- `pi_dashboard/server.py` - `PiDashboardServer`: databases, routers, and the background task that records metrics
- `pi_dashboard/system_metrics_handler.py` - Reads CPU, memory, disk, uptime and temperature with psutil and `/sys`
- `pi_dashboard/docker_container_handler.py` - Lists, starts, stops, restarts and updates containers, and reads their logs
- `pi_dashboard/db/` - SQLite managers for metrics and notes, stored in `data/`
- `pi_dashboard/routers/` - `/api/system`, `/api/containers` and `/api/notes`
- `pi-dashboard-frontend/src/app/` - The `dashboard`, `system` and `notes` pages
- `pi-dashboard-frontend/src/contexts/SystemContext.tsx` - Shares system data between pages
- `configuration/config.json` - How often metrics are recorded and how long they're kept, alongside the template's settings

## Rules That Are Easy to Break

- **There is no login in this app.** nginx checks it through rocket-auth-server, so the container publishes no ports and joins the external `authnet` network. Anyone who can reach the port directly has full access, so never publish it beyond `127.0.0.1`.
- **`NGINX_PROXY_URL`:** when it's set, requests without an `X-Forwarded-Proto` header are redirected to that URL, apart from ones from `127.0.0.1`. Leave it empty for local development.
- **The container has a lot of access:** it mounts the host's disk read-only at `/host` and the Docker socket. Through the socket, this app can control every container on the Pi.
- **Host paths:** read host files with `get_host_path()`, which adds `HOST_ROOT`. It's `/` by default and `/host` in the Docker image, so metrics fail in a container that doesn't mount the disk there.
- **Updating a container** pulls its image and recreates it with its own settings, including Docker Compose's labels. Docker's API mixes those with the old image's settings, so leave out whatever matches the old image, or the new image's settings are never used. The old container is kept until the new one has started.
- **Notes have one endpoint for changes:** `POST /api/notes/` takes an `action` of `create`, `update` or `delete`, and the note in a nested `note` object.

## Commands

```sh
uv sync --all-extras             # Install dependencies
uv run pi-dashboard              # Start the server on http://localhost:8000
uv run -m pytest                 # Run tests with coverage (minimum 80%)
uv run -m ty check .             # Type checking
uv run -m ruff check .           # Linting
uv run -m ruff format .          # Formatting

# Frontend, from pi-dashboard-frontend/
npm ci                           # Install dependencies
npm run dev                      # Start on http://localhost:3000, with /api sent to the backend in ../.env
npm run quality                  # Type checking, linting and formatting
npm run test:coverage            # Run tests with coverage

# Docker, without needing nginx or the authnet network
export COMPOSE_FILE=docker-compose.yml:docker-compose.dev.yml  # Publishes on 127.0.0.1 only
docker compose up --build -d
docker compose down
```

## Conventions

- Docstrings on everything, with `:param type name:` fields. Type hints everywhere.
- Endpoints return a subclass of `BaseResponse` (`message` and `timestamp`) and are registered with `add_route(..., limited=True)`. Errors are raised as `HTTPException`.
- Keep `src/lib/types.ts` in step with `models.py`.
- These frontend files are the same in `python-steganographer`, so change both: `src/app/globals.css` (the neon terminal theme), `src/app/not-found.tsx`, `Footer`, `HealthIndicator` and `Navigation` in `src/components/`, and their tests. What differs between the sites is in `src/lib/site.ts`.
- The version must match in `pyproject.toml`, `uv.lock` and the frontend's `package.json`. Merging a new version to `main` publishes a release and a Docker image.
