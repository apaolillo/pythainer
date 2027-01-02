# Copyright (C) 2024 Antonio Paolillo. All rights reserved.
# SPDX-License-Identifier: MIT

"""
This utility module provides a set of functions to assist in the process of building Docker images
for projects. It includes functions for setting up Docker builders, handling project-specific
configurations, and ensuring clean installations of software components like CMake, as well as
managing the cloning and building of projects from Git repositories.
"""

import re
from pathlib import Path
from typing import Dict, Iterable, List

from pythainer.builders import DockerBuilder, PartialDockerBuilder
from pythainer.builders.commands.run.mounts import RunMount
from pythainer.sysutils import PathType


def _project_cleanup_commands(
    path: PathType,
    cleanup: bool,
) -> List[str]:
    """
    Generates commands for cleaning up a project directory after build operations.

    Parameters:
        path (PathType): The path to the project directory to clean up.
        cleanup (bool): Whether to perform cleanup operations.

    Returns:
        List[str]: A list of shell commands for cleaning up the project directory.
    """
    if not cleanup:
        return []

    username_tag = "${USER_NAME}:${USER_NAME}"
    commands = [
        f"(rm -rf {path} || true)",
        f"(sudo chown -f --recursive {username_tag} {path} || true)",
        f"rm -rf {path}",
    ]

    return commands


def cmake_build_install(
    builder: DockerBuilder,
    version: str,
    workdir: PathType,
    cleanup: bool = True,
) -> None:
    """
    Configures and builds CMake from source, then installs it using the provided DockerBuilder.

    Parameters:
        builder (DockerBuilder): The DockerBuilder instance to use for commands.
        version (str): The version of CMake to install.
        workdir (PathType): The working directory inside the Docker image.
        cleanup (bool): Whether to clean up the build artifacts. Defaults to True.
    """
    version_str = "${cmake_version}"
    pkg_name = f"cmake-{version_str}.tar.gz"
    url = f"https://github.com/Kitware/CMake/releases/download/v{version_str}/{pkg_name}"

    cmake_dirname = "cmake-${cmake_version}"
    cmake_pathname = Path(workdir) / cmake_dirname

    builder.workdir(path=workdir)
    builder.arg(name="cmake_version", value=version)
    builder.run(command=f"wget --quiet {url}")
    builder.run(command=f"tar -xf {pkg_name}")
    builder.workdir(path=cmake_dirname)
    builder.run_multiple(
        commands=[
            "./bootstrap --parallel=$(nproc)",
            "make -j $(nproc)",
            "sudo make install",
        ]
        + _project_cleanup_commands(
            path=cmake_pathname,
            cleanup=cleanup,
        )
    )


def project_git_clone(
    builder: PartialDockerBuilder,
    workdir: PathType,
    git_url: str,
    commit: str,
    target_dirname: str = "",
    submodule_init_recursive: bool = False,
    single_run_command: bool = False,
    shallow: bool = False,
    mounts: Iterable[RunMount] | None = None,
) -> str:
    """
    Clones a Git repository at a specified commit into a Docker environment, optionally initializing
    submodules.

    Parameters:
        builder (PartialDockerBuilder): The Docker builder to execute the commands.
        workdir (PathType): The working directory in the Docker environment.
        git_url (str): The URL of the Git repository to clone.
        commit (str): The specific commit to check out.
        submodule_init_recursive (bool): Whether to recursively initialize submodules.
        shallow (bool): Whether to use --depth 1 for the clone and submodule init.
        mounts (Iterable[RunMount]): Optional mounts to use during the clone process.

    Returns:
        str: The name of the repository directory.
    """
    if target_dirname:
        repo_name = target_dirname
    else:
        repo_name = git_url.split("/")[-1]
        if repo_name.endswith(".git"):
            repo_name = repo_name[:-4]

    target_dirname_suffix = f" {target_dirname.strip()}" if target_dirname else ""
    depth_flag = " --depth 1" if shallow else ""

    # 1. Clone
    branch_flag = f" --branch {commit}" if (shallow and commit) else ""
    clone_cmd = f"git clone{depth_flag}{branch_flag} {git_url}{target_dirname_suffix}"

    # 2. Checkout (only needed for full clones with a specific commit)
    checkout_cmd = f"git checkout {commit}" if (not shallow and commit) else None

    # 3. Submodules
    if submodule_init_recursive:
        submodule_cmd = f"git submodule update --init --recursive{depth_flag}"
    else:
        submodule_cmd = None

    if single_run_command:
        commands = [f"cd {workdir}", clone_cmd, f"cd {repo_name}"]
        if checkout_cmd:
            commands.append(checkout_cmd)
        if submodule_cmd:
            commands.append(submodule_cmd)
        builder.run_multiple(commands=commands, mounts=mounts)
    else:
        builder.workdir(path=workdir)
        builder.run(command=clone_cmd, mounts=mounts)
        builder.workdir(path=repo_name)
        if checkout_cmd:
            builder.run(command=checkout_cmd, mounts=mounts)
        if submodule_cmd:
            builder.run(command=submodule_cmd, mounts=mounts)

    return target_dirname if target_dirname_suffix else repo_name


def project_cmake_build_install(
    builder: PartialDockerBuilder,
    workdir: PathType,
    repo_name: str,
    cmake_src_dir: str = "..",
    generator: str = "",
    cmake_options: Dict[str, str] | None = None,
    install: bool = True,
    cleanup: bool = True,
) -> None:
    """
    Configures, builds, and optionally installs a project using CMake within a Docker environment.

    Parameters:
        builder (PartialDockerBuilder): The builder to use for Docker commands.
        workdir (PathType): The base directory for the project within the Docker environment.
        repo_name (str): The name of the repository containing the source code.
        cmake_src_dir (str): The path to the source code directory.
        generator (str): The make system generator to use (e.g., 'ninja', 'make').
        cmake_options (Dict[str, str]): Options to pass to the cmake command.
        install (bool): Whether to run the 'make install' or equivalent command.
        cleanup (bool): Whether to clean up build artifacts and temporary files after installation.
                        Defaults to True.
    """
    cmake_src_dir = cmake_src_dir if cmake_src_dir else ".."

    if generator or cmake_options:
        list_options = []
        if generator:
            list_options += [f"-G {generator}"]
        if cmake_options:
            list_options += [f"-D{k}={v}" for k, v in cmake_options.items()]

        spaces = " " * 8
        list_options_fmt = [f"{spaces}{o} \\\n" for o in list_options]
        cmake_cmd = "cmake \\\n" + "".join(list_options_fmt) + f"{spaces}{cmake_src_dir}"
    else:
        cmake_cmd = f"cmake {cmake_src_dir}"
    if not generator:
        generator = "make"

    generator_command = generator.lower()

    build_command = f"{generator_command}" if generator else "make"

    commands = [
        "mkdir build",
        "cd build",
        cmake_cmd,
        f"{build_command} -j $(nproc)",
    ]
    if install:
        commands.append(f"sudo {generator_command} install")
    commands += _project_cleanup_commands(
        path=Path(workdir) / repo_name,
        cleanup=cleanup,
    )

    builder.run_multiple(commands=commands)


def project_git_cmake_build_install(
    builder: PartialDockerBuilder,
    workdir: PathType,
    git_url: str,
    commit: str,
    patch_commands: List[str] = (),
    submodule_init_recursive: bool = False,
    cmake_src_dir: str = "..",
    generator: str = "",
    cmake_options: Dict[str, str] | None = None,
    install: bool = True,
    cleanup: bool = True,
    mounts: Iterable[RunMount] | None = None,
) -> None:
    """
    Clones a project from a Git repository, applies optional patches, and builds it using CMake in
    a Docker environment.

    Parameters:
        builder (DockerBuilder): The Docker builder to execute the commands.
        workdir (PathType): The directory within the Docker environment where the project will be
                            built.
        git_url (str): The URL of the Git repository to clone.
        commit (str): The commit hash to checkout.
        patch_commands (List[str]): A list of shell commands to apply patches or other pre-build
                                    modifications.
        submodule_init_recursive (bool): Whether to recursively initialize Git submodules.
        cmake_src_dir (str): The path to the source code directory.
        generator (str): The make system generator to use with CMake (e.g., 'ninja', 'make').
        cmake_options (Dict[str, str]): A dictionary of CMake options to pass to the cmake command.
        install (bool): Whether to run the 'make install' or equivalent command.
        cleanup (bool): Whether to clean up after building. Defaults to True.
        mounts (Iterable[RunMount]): Optional mounts to use during the clone process.
    """
    repo_name = project_git_clone(
        builder=builder,
        workdir=workdir,
        git_url=git_url,
        commit=commit,
        submodule_init_recursive=submodule_init_recursive,
        mounts=mounts,
    )

    for patch_command in patch_commands:
        builder.run(command=patch_command)

    project_cmake_build_install(
        builder=builder,
        workdir=workdir,
        repo_name=repo_name,
        cmake_src_dir=cmake_src_dir,
        generator=generator,
        cmake_options=cmake_options,
        install=install,
        cleanup=cleanup,
    )


def install_package_from_deb(
    package_name: str,
    package_path: PathType = Path("/tmp"),
    use_dpkg_install: bool = False,
) -> str:
    """
    Return a command to install a package from a .deb file.
    """
    if package_path:
        package_name = Path(package_path) / package_name
    if not str(package_name).endswith(".deb"):
        package_name = f"{package_name}.deb"
    if use_dpkg_install:
        return f"dpkg -i {package_name}"
    return f"apt-get install {package_name}"


def project_deb_download_install(
    builder: PartialDockerBuilder,
    workdir: PathType,
    package_name: str,
    package_url: str,
    install: bool = True,
    cleanup: bool = True,
    extra_commands_before_install: list[str] = None,
    extra_commands_after_install: list[str] = None,
    use_dpkg_install: bool = False,
) -> None:
    """
    Downloads and installs a .deb package in Docker.

    Parameters:
        builder (PartialDockerBuilder): The Docker builder to execute commands.
        workdir (PathType): Directory within Docker for downloading package.
        package_name (str): Name of the package.
        package_url (str): URL to download the package.
        install (bool): Install the package after download. Default is True.
        cleanup (bool): Remove the package after install. Default is True.
        extra_commands_before_install (list[str]): Commands before installation.
        extra_commands_after_install (list[str]): Commands after installation.
        use_dpkg_install (bool): Use dpkg to install. Default is False.
    """
    commands = [
        f"wget -qO {Path(workdir) / package_name}.deb {package_url}",
    ]

    if install:
        if extra_commands_before_install is not None:
            commands.extend(extra_commands_before_install)
        commands.append(
            install_package_from_deb(
                package_name=package_name,
                package_path=workdir,
                use_dpkg_install=use_dpkg_install,
            )
        )
        if extra_commands_after_install is not None:
            commands.extend(extra_commands_after_install)
    if cleanup:
        commands.append(f"rm -f {Path(workdir) / package_name}.deb")

    builder.run_multiple(commands=commands)


def heredoc_file(
    builder: PartialDockerBuilder,
    container_filename: PathType,
    file_content: str | None = None,
    host_filename: PathType | None = None,
    *,
    run_delimiter: str = "PYTHAINER_RUN_EOF",
    file_delimiter: str = "PYTHAINER_FILE_EOF",
) -> None:
    """
    Writes a text file into the image, its content embedded in the Dockerfile as a here-document.

    The content is given either as a string (`file_content`) or as a file of the host
    (`host_filename`), which is read when this function is called: nothing is copied from the
    build context. The file is written by a RUN instruction, so it belongs to the current user
    of the builder, and a relative `container_filename` is resolved against the current working
    directory of the image.

    The content is written as is, without any variable expansion, except that the blank lines
    at its beginning and at its end are dropped. The resulting file ends with a newline.

    Two here-documents are nested: one gives the script of the RUN instruction, the other the
    content of the file. No line of the content may be equal to one of their delimiters; pass
    other delimiters for a content that has such a line.

    Parameters:
        builder (PartialDockerBuilder): The builder to add the RUN instruction to.
        container_filename (PathType): The path of the file to write inside the image. It is
                                       passed unquoted to the shell, so it may contain
                                       variables such as ${USER_NAME}.
        file_content (str | None): The content of the file.
        host_filename (PathType | None): The path of a host file whose content to use.
        run_delimiter (str): The delimiter of the here-document of the RUN instruction.
        file_delimiter (str): The delimiter of the here-document of the file content.

    Raises:
        ValueError: If not exactly one of `file_content` and `host_filename` is given, if the
                    delimiters are not two different words made of letters, digits and
                    underscores, or if a line of the content is equal to one of them.
    """
    if (file_content is None) == (host_filename is None):
        raise ValueError("Exactly one of file_content and host_filename must be given.")

    delimiters = (run_delimiter, file_delimiter)
    if run_delimiter == file_delimiter or not all(
        re.fullmatch(r"[A-Za-z0-9_]+", delimiter) for delimiter in delimiters
    ):
        raise ValueError(
            "The delimiters must be two different words made of letters, digits and "
            f"underscores, got {delimiters}."
        )

    if host_filename is not None:
        file_content = Path(host_filename).read_text(encoding="utf-8")

    lines = file_content.strip("\n").splitlines()
    if any(line in delimiters for line in lines):
        raise ValueError(
            f"A line of the content is equal to one of the delimiters {delimiters}: "
            "pass other delimiters with run_delimiter and file_delimiter."
        )

    script_lines = [
        f"<<'{run_delimiter}'",
        f"cat > {container_filename} <<'{file_delimiter}'",
        *lines,
        file_delimiter,
        run_delimiter,
    ]
    builder.run(command="\n".join(script_lines))
