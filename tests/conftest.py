"""Pytest fixtures for the application's unit tests."""

from collections.abc import Generator
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from slowapi import Limiter
from sqlalchemy import create_engine
from sqlalchemy.pool import NullPool

from pi_dashboard.db import MetricsDatabaseManager, NotesDatabaseManager
from pi_dashboard.docker_container_handler import DockerContainerHandler
from pi_dashboard.models import (
    DashboardDatabaseConfig,
    DatabaseAction,
    MetricsConfig,
    NoteEntry,
    PiDashboardConfig,
    SystemInfo,
    SystemMetrics,
    current_timestamp_int,
)
from pi_dashboard.routers import ContainerRouter, NotesRouter, SystemRouter
from pi_dashboard.server import CONTAINER_ROUTER, NOTES_ROUTER, SYSTEM_ROUTER


# Pi Dashboard server configuration fixtures
@pytest.fixture
def mock_database_config(tmp_path: Path) -> DashboardDatabaseConfig:
    """Provide a DashboardDatabaseConfig instance for testing."""
    return DashboardDatabaseConfig(
        db_directory=tmp_path / "data",
        metrics_db_filename="test_metrics.db",
        metrics_lifetime_days=7,
        notes_db_filename="test_notes.db",
    )


@pytest.fixture
def mock_metrics_config() -> MetricsConfig:
    """Provide a MetricsConfig instance for testing."""
    return MetricsConfig.model_validate({})


@pytest.fixture
def mock_pi_dashboard_config(
    mock_database_config: DashboardDatabaseConfig, mock_metrics_config: MetricsConfig
) -> PiDashboardConfig:
    """Provide a PiDashboardConfig instance for testing."""
    return PiDashboardConfig(db=mock_database_config, metrics=mock_metrics_config)


# Database fixtures
@pytest.fixture
def mock_metrics_database_manager(
    mock_database_config: DashboardDatabaseConfig,
    mock_system_metrics: SystemMetrics,
    mock_system_metrics_old: SystemMetrics,
) -> Generator[MetricsDatabaseManager]:
    """Provide a MetricsDatabaseManager instance for testing."""
    db_manager = MetricsDatabaseManager()
    db_manager.configure(db_config=mock_database_config)
    pooled_engine = db_manager.engine
    db_manager.engine = create_engine(pooled_engine.url, poolclass=NullPool)
    pooled_engine.dispose()
    db_manager.perform_system_metrics_action(system_metrics=mock_system_metrics, action=DatabaseAction.CREATE)
    db_manager.perform_system_metrics_action(system_metrics=mock_system_metrics_old, action=DatabaseAction.CREATE)
    yield db_manager
    db_manager.engine.dispose()


@pytest.fixture
def mock_notes_database_manager(
    mock_database_config: DashboardDatabaseConfig, mock_note_entry_1: NoteEntry
) -> Generator[NotesDatabaseManager]:
    """Provide a NotesDatabaseManager instance for testing."""
    db_manager = NotesDatabaseManager()
    db_manager.configure(db_config=mock_database_config)
    pooled_engine = db_manager.engine
    db_manager.engine = create_engine(pooled_engine.url, poolclass=NullPool)
    pooled_engine.dispose()
    db_manager.perform_note_action(note_entry=mock_note_entry_1, action=DatabaseAction.CREATE)
    yield db_manager
    db_manager.engine.dispose()


# Metrics model fixtures
@pytest.fixture
def mock_system_info() -> SystemInfo:
    """Provide a SystemInfo instance for testing."""
    return SystemInfo(
        hostname="test-host",
        system="test-system",
        release="1.2.3",
        version="test-version",
        machine="test-machine",
        memory_total=8.0,
        disk_total=256.0,
    )


@pytest.fixture
def mock_system_metrics() -> SystemMetrics:
    """Provide a SystemMetrics instance for testing."""
    return SystemMetrics(
        id=None,
        cpu_usage=45.5,
        memory_usage=60.2,
        disk_usage=70.1,
        uptime=123456,
        temperature=55.0,
        timestamp=current_timestamp_int(),
    )


@pytest.fixture
def mock_system_metrics_old(mock_database_config: DashboardDatabaseConfig) -> SystemMetrics:
    """Provide an old SystemMetrics instance for testing."""
    return SystemMetrics(
        id=None,
        cpu_usage=45.5,
        memory_usage=60.2,
        disk_usage=70.1,
        uptime=123456,
        temperature=55.0,
        timestamp=current_timestamp_int() - ((mock_database_config.metrics_lifetime_days + 1) * 86400),
    )


# Notes models fixtures
@pytest.fixture
def mock_note_entry_1() -> NoteEntry:
    """Provide a NoteEntry instance for testing."""
    return NoteEntry(
        id=None,
        title="Test note",
        content="This is a test note entry.",
        time_created=123,
        time_updated=123,
    )


@pytest.fixture
def mock_note_entry_2() -> NoteEntry:
    """Provide a NoteEntry instance for testing."""
    return NoteEntry(
        id=None,
        title="Test note 2",
        content="This is another test note entry.",
        time_created=234,
        time_updated=234,
    )


# Docker fixtures
@pytest.fixture
def mock_container() -> MagicMock:
    """Provide a mock Docker container."""
    container = MagicMock()
    container.short_id = "container_short_id"
    container.name = "test-container"
    container.status = "running"
    container.ports = {
        "443/tcp": [{"HostIp": "0.0.0.0", "HostPort": "443"}],  # noqa: S104
        "80/tcp": [{"HostIp": "0.0.0.0", "HostPort": "8080"}],  # noqa: S104
    }

    # Mock image
    mock_image = MagicMock()
    mock_image.tags = ["test/image:latest"]
    mock_image.id = "sha256:abcdef123456"
    mock_image.attrs = {
        "Config": {
            "Env": ["PATH=/bin", "VERSION=1"],
            "Entrypoint": ["/entrypoint.sh"],
            "Cmd": ["serve"],
            "Labels": {"image.version": "1"},
        }
    }
    container.image = mock_image

    # Mock logs
    container.logs.return_value = b"log line 1\nlog line 2\nlog line 3\n"

    # Mock attrs
    container.attrs = {
        "Id": "0123456789abcdef",
        "Created": "2024-01-01T00:00:00.000000000Z",
        "Config": {
            "Image": "test/image:latest",
            "Hostname": "0123456789ab",
            "Env": ["ENV_VAR=value", "PATH=/bin", "VERSION=1"],
            "Entrypoint": ["/entrypoint.sh"],
            "Cmd": ["serve"],
            "Labels": {
                "image.version": "1",
                "com.docker.compose.project": "test-project",
                "com.docker.compose.image": "sha256:abcdef123456",
            },
            "Healthcheck": {"Test": ["CMD", "true"]},
        },
        "HostConfig": {
            "PortBindings": {"443/tcp": [{"HostPort": "443"}]},
            "Binds": ["/data:/app/data"],
            "NetworkMode": "bridge",
            "RestartPolicy": {"Name": "unless-stopped"},
        },
        "NetworkSettings": {
            "Networks": {"authnet": {"Aliases": ["test-service", "0123456789ab"], "IPAMConfig": None}},
        },
    }

    return container


@pytest.fixture
def mock_docker_client(mock_container: MagicMock) -> MagicMock:
    """Provide a mock Docker client for testing."""
    client = MagicMock()
    client.ping.return_value = True
    client.containers.list.return_value = [mock_container]

    # Mock creating a container to replace the existing one
    new_container = MagicMock()
    new_container.short_id = "new_container_short_id"
    new_container.name = "test-container"
    client.images.pull.return_value.id = "sha256:fedcba654321"
    client.api.create_container_from_config.return_value = {"Id": "new_container_id"}
    client.containers.get.side_effect = lambda container_id: (
        new_container if container_id == "new_container_id" else mock_container
    )

    return client


@pytest.fixture
def mock_docker_container_handler(mock_docker_client: MagicMock) -> DockerContainerHandler:
    """Provide a DockerContainerHandler instance with mocked Docker client."""
    with (
        patch("docker.from_env", return_value=mock_docker_client),
    ):
        return DockerContainerHandler()


# Server fixtures
@pytest.fixture(autouse=True)
def mock_asyncio_sleep() -> Generator[None]:
    """Patch asyncio.sleep to avoid actual delays in tests."""
    with patch("asyncio.sleep"):
        yield


@pytest.fixture(autouse=True)
def mock_limiter() -> Limiter:
    """Provide a mock Limiter instance for testing."""
    mock_limiter = MagicMock(spec=Limiter)
    mock_limiter.limit.return_value = MagicMock(return_value=MagicMock())
    return mock_limiter


@pytest.fixture
def mock_container_router(
    mock_limiter: Limiter, mock_docker_container_handler: DockerContainerHandler
) -> ContainerRouter:
    """Provide a ContainerRouter instance for testing."""
    CONTAINER_ROUTER.configure(
        limiter=mock_limiter,
        rate_limit="10/minute",
    )
    CONTAINER_ROUTER.setup_routes()
    CONTAINER_ROUTER.configure_router(container_handler=mock_docker_container_handler)
    return CONTAINER_ROUTER


@pytest.fixture
def mock_notes_router(
    mock_limiter: Limiter,
    mock_notes_database_manager: NotesDatabaseManager,
) -> NotesRouter:
    """Provide a NotesRouter instance for testing."""
    NOTES_ROUTER.configure(
        limiter=mock_limiter,
        rate_limit="10/minute",
    )
    NOTES_ROUTER.setup_routes()
    NOTES_ROUTER.configure_router(db=mock_notes_database_manager)
    return NOTES_ROUTER


@pytest.fixture
def mock_system_router(
    mock_limiter: Limiter,
    mock_metrics_database_manager: MetricsDatabaseManager,
) -> SystemRouter:
    """Provide a SystemRouter instance for testing."""
    SYSTEM_ROUTER.configure(
        limiter=mock_limiter,
        rate_limit="10/minute",
    )
    SYSTEM_ROUTER.setup_routes()
    SYSTEM_ROUTER.configure_router(db=mock_metrics_database_manager)
    return SYSTEM_ROUTER
