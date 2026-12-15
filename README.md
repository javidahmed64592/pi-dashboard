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

A FastAPI-based dashboard for monitoring on a Raspberry Pi.

<!-- omit from toc -->
## Table of Contents
- [Prerequisites](#prerequisites)
- [Quick Start](#quick-start)
  - [Installation](#installation)
  - [Configuration](#configuration)
  - [Managing the Container](#managing-the-container)
- [License](#license)

## Prerequisites

- Docker and Docker Compose installed
- Linux system

## Quick Start

### Installation

Download the latest release from [GitHub Releases](https://github.com/javidahmed64592/pi-dashboard/releases).

### Configuration

Rename `.env.example` to `.env` and edit it to configure the server.

- `HOST`: Server host address (default: 0.0.0.0)
- `PORT`: Server port (default: 8000)

### Network Access

The container publishes no ports, so it can only be reached through the [rocket-auth-server](https://github.com/javidahmed64592/rocket-auth-server) nginx proxy, which handles login.
Both stacks share the `authnet` Docker network, so start rocket-auth-server first to create it.
Nginx reaches this app at `http://pi-dashboard:<PORT>`.

To run it without the proxy for local development, use the override file from this repository, which publishes the port on `127.0.0.1` only:

```sh
docker compose -f docker-compose.yml -f docker-compose.dev.yml up --build -d
```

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

**Note:** You may need to add your user to the Docker group and log out/in for permission changes to take effect:
```sh
sudo usermod -aG docker ${USER}
```

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
