#!/usr/bin/env python3
# Copyright (C) 2025 Vrije Universiteit Brussel. All rights reserved.
# SPDX-License-Identifier: MIT

"""
Intel VTune Docker Builder.

Minimal working version of getting the Intel VTune profiler into the docker container.
This does not yet include the sampler as there is some gcc clash.
This means that a large part of the tools are not yet available.

To run the GUI version of the tool in the container use:
/opt/intel/oneapi/vtune/latest/bin64/vtune-gui
"""

from pythainer.builders import UbuntuDockerBuilder
from pythainer.examples.builders import get_user_gui_builder, vtune_builder
from pythainer.examples.runners import gui_runner, personal_runner
from pythainer.runners import DockerRunner


def get_builder(
    image_name: str = "vtune",
    base_image: str = "ubuntu:24.04",
) -> UbuntuDockerBuilder:
    """
    Create an Ubuntu-based Docker builder with GUI support and Intel VTune installed.

    Args:
        image_name (str, optional):
            Name/tag for the resulting Docker image.
            Defaults to "vtune".
        base_image (str, optional):
            Base Ubuntu image tag.
            Defaults to "ubuntu:24.04".

    Returns:
        UbuntuDockerBuilder: Fully configured Docker builder with VTune installed.
    """
    work_dir = "/home/${USER_NAME}/workspace"
    lib_dir = f"{work_dir}/libraries"

    docker_builder = get_user_gui_builder(
        image_name=image_name,
        base_ubuntu_image=base_image,
        lib_dir=lib_dir,
    )

    docker_builder.user()
    docker_builder |= vtune_builder()

    docker_builder.space()
    docker_builder.workdir(path=work_dir)

    return docker_builder


def buildrun() -> None:
    """
    Build the Docker image and run it interactively with GUI and personal runner settings.

    The host's /usr/src is mounted in the container.
    """
    builder = get_builder()
    builder.build()

    runner = builder.get_runner()
    runner |= DockerRunner(volumes={"/usr/src/": "/usr/src/"})
    runner |= gui_runner()
    runner |= personal_runner()
    runner.run()


def main() -> None:
    """
    Main entry point: builds and runs the VTune Docker container.
    """
    buildrun()


if __name__ == "__main__":
    main()
