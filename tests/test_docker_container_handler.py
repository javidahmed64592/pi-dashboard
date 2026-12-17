"""Unit tests for the pi_dashboard.docker_container_handler module."""

from unittest.mock import MagicMock, PropertyMock

import pytest
from docker.errors import APIError, ImageNotFound

from pi_dashboard.docker_container_handler import DockerContainerHandler


class TestExtractPrimaryPort:
    """Tests for extracting primary port."""

    @pytest.mark.parametrize(
        ("ports", "expected"),
        [
            (
                {
                    "443/tcp": [{"HostPort": "443", "HostIp": "0.0.0.0"}],  # noqa: S104
                    "80/tcp": [{"HostPort": "8080", "HostIp": "0.0.0.0"}],  # noqa: S104
                },
                "443",
            ),
            ({}, None),
            ({"443/tcp": None}, None),
        ],
    )
    def test_extract_primary_port_standard(
        self, mock_docker_container_handler: DockerContainerHandler, ports: dict, expected: str | None
    ) -> None:
        """Test extracting port from standard port mappings."""
        assert mock_docker_container_handler._extract_primary_port(ports) == expected


class TestCheckDockerAvailable:
    """Tests for checking Docker daemon availability."""

    def test_docker_available(self, mock_docker_container_handler: DockerContainerHandler) -> None:
        """Test when Docker daemon is available."""
        mock_docker_container_handler._check_docker_available()

    def test_docker_unavailable(self, mock_docker_container_handler: DockerContainerHandler) -> None:
        """Test when Docker daemon is unavailable."""
        mock_docker_container_handler.client = None

        with pytest.raises(APIError, match="Docker daemon not available"):
            mock_docker_container_handler._check_docker_available()


class TestListContainers:
    """Tests for listing Docker containers."""

    def test_list_containers(
        self, mock_docker_container_handler: DockerContainerHandler, mock_container: MagicMock
    ) -> None:
        """Test successfully listing containers."""
        containers = mock_docker_container_handler.list_containers()

        assert len(containers) == 1

        container = containers[0]
        assert container.container_id == "container_short_id"
        assert container.name == "test-container"
        assert container.image == "test/image:latest"
        assert container.status == "running"
        assert container.port == "443"

    def test_list_containers_with_deleted_image(
        self, mock_docker_container_handler: DockerContainerHandler, mock_docker_client: MagicMock
    ) -> None:
        """Test listing containers when the image has been deleted."""
        # Create a mock container with an image that raises ImageNotFound
        container = MagicMock()
        container.short_id = "container_short_id"
        container.name = "test-container-deleted-image"
        container.status = "running"
        container.ports = {"80/tcp": [{"HostIp": "0.0.0.0", "HostPort": "8080"}]}  # noqa: S104
        container.attrs = {"Image": "sha256:36dc4d37740d30a06fd53e1f1a858417369d45cec30aaa60908cf108a954c9db"}

        # Mock the image property to raise ImageNotFound
        type(container).image = PropertyMock(side_effect=ImageNotFound("No such image"))

        # Set up the mock client to return this container
        mock_docker_client.containers.list.return_value = [container]

        # List containers should handle the exception gracefully
        containers = mock_docker_container_handler.list_containers()

        assert len(containers) == 1
        container_result = containers[0]
        assert container_result.container_id == "container_short_id"
        assert container_result.name == "test-container-deleted-image"
        assert container_result.image == "sha256:36dc4"  # First 12 chars of the image ID
        assert container_result.status == "running"
        assert container_result.port == "8080"


class TestStartContainer:
    """Tests for starting Docker containers."""

    def test_start_container(
        self, mock_docker_container_handler: DockerContainerHandler, mock_container: MagicMock
    ) -> None:
        """Test successfully starting a container."""
        container_name = mock_docker_container_handler.start_container("abc123")
        assert container_name == "test-container"
        mock_container.start.assert_called_once()


class TestStopContainer:
    """Tests for stopping Docker containers."""

    def test_stop_container(
        self, mock_docker_container_handler: DockerContainerHandler, mock_container: MagicMock
    ) -> None:
        """Test successfully stopping a container."""
        container_name = mock_docker_container_handler.stop_container(container_id="abc123", timeout=10)
        assert container_name == "test-container"
        mock_container.stop.assert_called_once_with(timeout=10)


class TestRestartContainer:
    """Tests for restarting Docker containers."""

    def test_restart_container(
        self, mock_docker_container_handler: DockerContainerHandler, mock_container: MagicMock
    ) -> None:
        """Test successfully restarting a container."""
        container_name = mock_docker_container_handler.restart_container(container_id="abc123", timeout=10)
        assert container_name == "test-container"
        mock_container.restart.assert_called_once_with(timeout=10)


class TestUpdateContainer:
    """Tests for updating Docker containers."""

    def test_update_container_success(
        self, mock_docker_container_handler: DockerContainerHandler, mock_container: MagicMock
    ) -> None:
        """Test successfully updating a container."""
        container_name, new_container_id = mock_docker_container_handler.update_container(
            container_id="abc123", timeout=10
        )

        assert container_name == "test-container"
        assert new_container_id == "new_container_short_id"

        # Verify the update process
        mock_docker_container_handler.client.images.pull.assert_called_once_with("test/image:latest")  # ty:ignore[missing-union-attribute]
        mock_container.stop.assert_called_once_with(timeout=10)
        mock_container.remove.assert_called_once()
        mock_docker_container_handler.client.api.start.assert_called_once_with("new_container_id")  # ty:ignore[missing-union-attribute]

    def test_update_container_keeps_its_configuration(
        self, mock_docker_container_handler: DockerContainerHandler, mock_container: MagicMock
    ) -> None:
        """Test that a container keeps its own settings, and gets the rest from the new image."""
        mock_docker_container_handler.update_container(container_id="abc123", timeout=10)

        create = mock_docker_container_handler.client.api.create_container_from_config  # ty:ignore[missing-union-attribute]
        create.assert_called_once()
        assert create.call_args.kwargs == {"name": "test-container"}
        config = create.call_args.args[0]
        assert config["Image"] == "test/image:latest"
        assert config["Env"] == ["ENV_VAR=value"]
        assert config["Healthcheck"] == {"Test": ["CMD", "true"]}
        assert config["HostConfig"] == mock_container.attrs["HostConfig"]
        assert config["Labels"] == {
            "com.docker.compose.project": "test-project",
            "com.docker.compose.image": "sha256:fedcba654321",
        }
        assert config["NetworkingConfig"]["EndpointsConfig"]["authnet"]["Aliases"] == ["test-service"]
        assert not {"Entrypoint", "Cmd", "Hostname"} & config.keys()

    def test_update_container_keeps_the_command_of_its_own_entrypoint(
        self, mock_docker_container_handler: DockerContainerHandler, mock_container: MagicMock
    ) -> None:
        """Test that the command is kept with an entrypoint, as Docker then ignores the image's command."""
        mock_container.attrs["Config"]["Entrypoint"] = ["/own.sh"]
        mock_docker_container_handler.update_container(container_id="abc123", timeout=10)

        config = mock_docker_container_handler.client.api.create_container_from_config.call_args.args[0]  # ty:ignore[missing-union-attribute]
        assert config["Entrypoint"] == ["/own.sh"]
        assert config["Cmd"] == ["serve"]

    def test_update_container_uses_the_image_tag_if_it_has_no_name(
        self, mock_docker_container_handler: DockerContainerHandler, mock_container: MagicMock
    ) -> None:
        """Test updating a container that was created from an image ID."""
        mock_container.attrs["Config"]["Image"] = "sha256:abcdef123456"
        mock_docker_container_handler.update_container(container_id="abc123", timeout=10)
        mock_docker_container_handler.client.images.pull.assert_called_once_with("test/image:latest")  # ty:ignore[missing-union-attribute]

    def test_update_container_without_an_image_name(
        self, mock_docker_container_handler: DockerContainerHandler, mock_container: MagicMock
    ) -> None:
        """Test that a container whose image has no name or tag is left alone."""
        mock_container.attrs["Config"]["Image"] = "sha256:abcdef123456"
        mock_container.image.tags = []
        with pytest.raises(APIError, match="no tags"):
            mock_docker_container_handler.update_container(container_id="abc123", timeout=10)
        mock_container.stop.assert_not_called()

    def test_update_container_restores_the_old_one_on_failure(
        self, mock_docker_container_handler: DockerContainerHandler, mock_container: MagicMock
    ) -> None:
        """Test that the old container is started again if the new one doesn't start."""
        api = mock_docker_container_handler.client.api  # ty:ignore[missing-union-attribute]
        api.start.side_effect = APIError("port is already allocated")

        with pytest.raises(APIError, match="port is already allocated"):
            mock_docker_container_handler.update_container(container_id="abc123", timeout=10)

        api.remove_container.assert_called_once_with("new_container_id", force=True)
        assert [call.args[0] for call in mock_container.rename.call_args_list] == [
            "test-container-old",
            "test-container",
        ]
        mock_container.start.assert_called_once()
        mock_container.remove.assert_not_called()


class TestGetContainerLogs:
    """Tests for getting Docker container logs."""

    def test_get_container_logs(
        self, mock_docker_container_handler: DockerContainerHandler, mock_container: MagicMock
    ) -> None:
        """Test successfully getting container logs."""
        logs = mock_docker_container_handler.get_container_logs("abc123", 100)

        assert logs == ["log line 1", "log line 2", "log line 3"]
        mock_container.logs.assert_called_once_with(tail=100, timestamps=False, stream=False)
