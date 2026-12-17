"""Docker container management handler."""

import logging

import docker
from docker.errors import APIError, ImageNotFound

from pi_dashboard.models import DockerContainer

logger = logging.getLogger(__name__)

COMPOSE_IMAGE_LABEL = "com.docker.compose.image"
OLD_CONTAINER_SUFFIX = "-old"


class DockerContainerHandler:
    """Handler for Docker container operations."""

    def __init__(self) -> None:
        """Initialize the DockerContainerHandler."""
        try:
            self.client = docker.from_env()
            self.client.ping()
            logger.info("Successfully connected to Docker daemon")
        except Exception:
            logger.exception("Failed to connect to Docker daemon")
            self.client = None

    @staticmethod
    def _extract_primary_port(ports: dict) -> str | None:
        """Extract the primary (first) port from Docker container.

        :param dict ports: Docker ports dictionary
        :return str | None: The first host port as a string, or None if no ports
        """
        if not ports:
            return None

        for host_bindings in ports.values():
            if host_bindings is None:
                continue

            for binding in host_bindings:
                host_port = binding.get("HostPort", "")
                if host_port:
                    return str(host_port)

        return None

    @staticmethod
    def _get_config_for_update(attrs: dict, image_name: str, image_config: dict, new_image_id: str) -> dict:
        """Get the configuration for recreating a container with a new image.

        Docker adds the image's own settings to a container's. Those are left out, so that the new image's are used.

        :param dict attrs: The attributes of the container to recreate
        :param str image_name: The name of the image
        :param dict image_config: The configuration of the image that the container was created from
        :param str new_image_id: The ID of the image to use instead
        :return dict: The configuration to create the new container with
        """
        config = dict(attrs["Config"])
        short_id = attrs["Id"][:12]

        # An entrypoint of the container's own replaces the image's command too, so its command has to be kept
        own_entrypoint = config.get("Entrypoint") != image_config.get("Entrypoint")
        for key, image_value in image_config.items():
            if key not in config or (key == "Cmd" and own_entrypoint):
                continue
            value = config[key]
            if value == image_value:
                del config[key]
            elif isinstance(value, dict) and isinstance(image_value, dict) and key != "Healthcheck":
                config[key] = {k: v for k, v in value.items() if k not in image_value or image_value[k] != v}
            elif key == "Env":
                config[key] = [variable for variable in value if variable not in (image_value or [])]

        # Docker names a container's host after its ID unless it's given a name
        if config.get("Hostname") == short_id:
            del config["Hostname"]

        # Docker Compose recreates a container whose image isn't the one in this label
        if COMPOSE_IMAGE_LABEL in (config.get("Labels") or {}):
            config["Labels"][COMPOSE_IMAGE_LABEL] = new_image_id

        endpoints = {
            name: {
                "Aliases": [alias for alias in network.get("Aliases") or [] if alias != short_id],
                "IPAMConfig": network.get("IPAMConfig"),
                "Links": network.get("Links"),
                "DriverOpts": network.get("DriverOpts"),
            }
            for name, network in attrs["NetworkSettings"]["Networks"].items()
        }
        return config | {
            "Image": image_name,
            "HostConfig": attrs["HostConfig"],
            "NetworkingConfig": {"EndpointsConfig": endpoints},
        }

    def _check_docker_available(self) -> None:
        """Check if Docker daemon is available.

        :raises APIError: If Docker daemon is not available
        """
        if not self.client:
            msg = "Docker daemon not available"
            logger.error(msg)
            raise APIError(msg)

    def list_containers(self) -> list[DockerContainer]:
        """List all Docker containers.

        :return list[DockerContainer]: List of containers
        """
        self._check_docker_available()

        containers = self.client.containers.list(all=True)  # ty:ignore[missing-union-attribute]
        docker_containers: list[DockerContainer] = []

        for container in containers:
            # Try to get image info, but handle case where image has been deleted
            try:
                image_name = container.image.tags[0] if container.image.tags else container.image.id[:12]
            except ImageNotFound:
                # Image was deleted - use the image ID from container attributes
                image_id = container.attrs.get("Image", "unknown")
                image_name = image_id[:12] if len(image_id) > 12 else image_id  # noqa: PLR2004
                logger.warning("Image not found for container %s, using ID: %s", container.name, image_name)

            primary_port = DockerContainerHandler._extract_primary_port(container.ports)

            docker_containers.append(
                DockerContainer(
                    container_id=container.short_id,
                    name=container.name,
                    image=image_name,
                    status=container.status,
                    port=primary_port,
                )
            )

        return docker_containers

    def start_container(self, container_id: str) -> str:
        """Start a Docker container.

        :param str container_id: The container ID to start
        :return str: The name of the started container
        """
        self._check_docker_available()

        container = self.client.containers.get(container_id)  # ty:ignore[missing-union-attribute]
        container.start()
        logger.info("Started container: %s (%s)", container.name, container_id)
        return str(container.name)

    def stop_container(self, container_id: str, timeout: int) -> str:
        """Stop a Docker container.

        :param str container_id: The container ID to stop
        :param int timeout: Timeout in seconds before forcefully killing the container
        :return str: The name of the stopped container
        """
        self._check_docker_available()

        container = self.client.containers.get(container_id)  # ty:ignore[missing-union-attribute]
        container.stop(timeout=timeout)
        logger.info("Stopped container: %s (%s)", container.name, container_id)
        return str(container.name)

    def restart_container(self, container_id: str, timeout: int) -> str:
        """Restart a Docker container.

        :param str container_id: The container ID to restart
        :param int timeout: Timeout in seconds before forcefully killing the container
        :return str: The name of the restarted container
        """
        self._check_docker_available()

        container = self.client.containers.get(container_id)  # ty:ignore[missing-union-attribute]
        container.restart(timeout=timeout)
        logger.info("Restarted container: %s (%s)", container.name, container_id)
        return str(container.name)

    def update_container(self, container_id: str, timeout: int) -> tuple[str, str]:
        """Update a Docker container by pulling latest image and recreating it.

        :param str container_id: The container ID to update
        :param int timeout: Timeout in seconds before forcefully killing the container
        :return tuple[str, str]: Tuple of (container_name, new_container_id)
        """
        self._check_docker_available()

        container = self.client.containers.get(container_id)  # ty:ignore[missing-union-attribute]
        container_name = container.name

        # The image's own tags can't be used if there is a name, as they move to the new image once it's pulled
        old_image = container.image
        image_name = container.attrs["Config"]["Image"]
        if image_name.startswith("sha256:"):
            if not old_image.tags:
                msg = f"Container {container_name} has an image with no tags; cannot update."
                logger.error(msg)
                raise APIError(msg)
            image_name = old_image.tags[0]

        logger.info("Pulling latest image: %s", image_name)
        new_image = self.client.images.pull(image_name)  # ty:ignore[missing-union-attribute]
        config = self._get_config_for_update(
            container.attrs, image_name, old_image.attrs.get("Config") or {}, new_image.id
        )

        # Keep the old container until the new one has started, so that a failed update can be undone
        logger.info("Stopping container: %s", container_name)
        container.stop(timeout=timeout)
        container.rename(f"{container_name}{OLD_CONTAINER_SUFFIX}")

        logger.info("Creating new container with updated image: %s", container_name)
        api = self.client.api  # ty:ignore[missing-union-attribute]
        new_container_id = None
        try:
            new_container_id = api.create_container_from_config(config, name=container_name)["Id"]
            api.start(new_container_id)
        except APIError:
            logger.exception("Failed to update container, restoring the old one: %s", container_name)
            if new_container_id:
                api.remove_container(new_container_id, force=True)
            container.rename(container_name)
            container.start()
            raise

        container.remove()
        new_container = self.client.containers.get(new_container_id)  # ty:ignore[missing-union-attribute]
        logger.info("Successfully updated container: %s", container_name)
        return container_name, new_container.short_id

    def get_container_logs(self, container_id: str, lines: int) -> list[str]:
        """Get logs for a Docker container.

        :param str container_id: The container ID
        :param int lines: Number of log lines to retrieve (tail)
        :return list[str]: List of log lines
        """
        self._check_docker_available()

        container = self.client.containers.get(container_id)  # ty:ignore[missing-union-attribute]
        raw_logs: bytes = container.logs(tail=lines, timestamps=False, stream=False)
        decoded = raw_logs.decode("utf-8", errors="replace")
        return [line for line in decoded.splitlines() if line]
