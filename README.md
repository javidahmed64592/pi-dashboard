[![Python](https://img.shields.io/badge/Python-3.13-3776AB?style=flat-square&logo=python&logoColor=ffd343)](https://docs.python.org/3.13/)
[![FastAPI](https://img.shields.io/badge/FastAPI-Latest-009688?style=flat&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Next.js](https://img.shields.io/badge/Next.js-16-black?style=flat-square&logo=next.js&logoColor=white)](https://nextjs.org/)
[![CI](https://img.shields.io/github/actions/workflow/status/javidahmed64592/pi-dashboard/ci.yml?branch=main&style=flat-square&label=CI&logo=github)](https://github.com/javidahmed64592/pi-dashboard/actions/workflows/ci.yml)
[![Build](https://img.shields.io/github/actions/workflow/status/javidahmed64592/pi-dashboard/build.yml?branch=main&style=flat-square&label=Build&logo=github)](https://github.com/javidahmed64592/pi-dashboard/actions/workflows/build.yml)
[![Docs](https://img.shields.io/github/actions/workflow/status/javidahmed64592/pi-dashboard/docs.yml?branch=main&style=flat-square&label=Docs&logo=github)](https://github.com/javidahmed64592/pi-dashboard/actions/workflows/docs.yml)
[![Docker](https://img.shields.io/github/actions/workflow/status/javidahmed64592/pi-dashboard/docker.yml?branch=main&style=flat-square&label=Docker&logo=github)](https://github.com/javidahmed64592/pi-dashboard/actions/workflows/docker.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

<!-- omit from toc -->
# Pi Dashboard

A dashboard for a Raspberry Pi: system metrics, Docker containers and notes in one place.

<!-- omit from toc -->
## Table of Contents
- [Features](#features)
- [Prerequisites](#prerequisites)
- [Quick Start](#quick-start)
  - [Installation](#installation)
  - [Configuration](#configuration)
  - [Managing the Container](#managing-the-container)
- [Running Behind rocket-auth-server](#running-behind-rocket-auth-server)
- [Your Data](#your-data)
- [Access to the Host](#access-to-the-host)
- [API](#api)
- [Development](#development)
- [License](#license)

## Features

- **Dashboard:** CPU, memory, disk and temperature at a glance, next to the containers and their logs
- **Containers:** start, stop, restart and update Docker containers. An update pulls the container's image and recreates it with the same settings, and puts the old one back if the new one doesn't start.
- **System:** graphs of up to 7 days of metrics, which also show when the Pi was off
- **Notes:** write, search and sort notes

## Prerequisites

- A Raspberry Pi or another Linux computer
- [Docker](https://docs.docker.com/get-docker/) with the Compose plugin
- [rocket-auth-server](https://github.com/javidahmed64592/rocket-auth-server), or another nginx setup that puts a login in front of the app

## Quick Start

### Installation

Download the latest release from [GitHub Releases](https://github.com/javidahmed64592/pi-dashboard/releases) and extract it.

### Configuration

Rename `.env.example` to `.env` and edit it to configure the server.

| Variable | Description |
| --- | --- |
| `HOST` | Address to listen on (default: `0.0.0.0`) |
| `PORT` | Port to listen on (default: `8000`) |
| `NGINX_PROXY_URL` | Public address of the site, such as `https://dashboard.example.com`. Requests that don't come through nginx are redirected there. |

### Managing the Container

```sh
# Start the container
docker compose up -d

# Stop the container
docker compose down

# Update to the latest version
docker compose pull && docker compose up -d

# View the logs
docker compose logs -f pi-dashboard
```

## Running Behind rocket-auth-server

[rocket-auth-server](https://github.com/javidahmed64592/rocket-auth-server) puts one login in front of every site on the home network. There is no login in the app itself, so it must only be reachable through that nginx. The container publishes no ports, and joins the `authnet` Docker network, which rocket-auth-server creates, so start that one first.

Then follow its [guide to adding a protected site](https://github.com/javidahmed64592/rocket-auth-server#adding-a-new-protected-site), with:

| Subdomain | Container | Port |
| --- | --- | --- |
| `dashboard` | `pi-dashboard` | `PORT` in `.env`, `8000` by default |

To try the app on your own computer without the proxy, see [Development](#development).

## Your Data

Metrics and notes are stored in SQLite databases in `data/`, next to `docker-compose.yml`. To back them up, stop the container and copy that folder.

Metrics are recorded every 10 seconds and kept for 7 days. These are `collection_interval` and `metrics_lifetime_days` in [`config.json`](configuration/config.json). To change them, save a copy of that file in a `configuration` folder next to `docker-compose.yml`, and add it to the container's volumes:

```yaml
volumes:
  - ./configuration:/app/configuration
```

## Access to the Host

The container can see and do a lot, so **never make it reachable without a login**:

- It mounts the Docker socket, so anyone who can open the app can control every container on the computer. Mounting the socket read-only doesn't prevent that.
- It mounts the whole disk read-only at `/host`, to read metrics and the name of the computer.

## API

Every page uses the API at `/api`, which other programs can use too.

| Method | Path | Does |
| --- | --- | --- |
| GET | `/api/health` | Report that the server is running |
| GET | `/api/system/info` | Get the computer's name, operating system, memory and disk size |
| GET | `/api/system/metrics` | Get the current metrics |
| POST | `/api/system/metrics/history` | Get the metrics of the last `last_n_seconds`, as at most about `max_data_points` points |
| GET | `/api/containers/` | List the containers |
| POST | `/api/containers/refresh` | List the containers again |
| POST | `/api/containers/{container_id}/start` | Start a container. `stop`, `restart` and `update` work the same way |
| GET | `/api/containers/{container_id}/logs` | Get the last `lines` lines of a container's logs |
| GET | `/api/notes/` | List the notes |
| POST | `/api/notes/` | Create, update or delete a note, depending on `action` |

## Development

The [Software Maintenance Guide](https://javidahmed64592.github.io/pi-dashboard/smg.html) explains how to run the app without Docker, how to test changes and how to release them.

To build and run the container from this repository, without needing nginx:

```sh
cp .env.example .env
docker compose -f docker-compose.yml -f docker-compose.dev.yml up --build -d
```

This publishes the app at <http://localhost:8000>, for this computer only.

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
