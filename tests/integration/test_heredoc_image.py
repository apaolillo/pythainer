# Copyright (C) 2027 Antonio Paolillo. All rights reserved.
# SPDX-License-Identifier: MIT
"""Integration test for `heredoc_file`.

This module requires a working Docker engine. It builds a minimal Alpine-based
image that holds a file written by `heredoc_file`, then reads the file back
from a container and checks that its content is the one given, character for
character.
"""

import subprocess

import pytest

from pythainer.builders import DockerBuilder
from pythainer.builders.utils import heredoc_file

pytestmark = pytest.mark.integration

CONTENT = """#!/bin/sh
# a comment line, then a blank line

echo "$HOME" '${USER}' `date` \\
    continued
\tindented with a tab
EOF
100% done
"""

DELIMITERS_CONTENT = """PYTHAINER_RUN_EOF
PYTHAINER_FILE_EOF
"""


def test_file_content_is_preserved() -> None:
    """Build a tiny Alpine image with two here-document files and read them back."""
    tag = "pythainer-itest:heredoc"
    builder = DockerBuilder(tag=tag, package_manager="")
    builder.from_image(tag="alpine:3.20")
    builder.workdir(path="/work")
    heredoc_file(builder=builder, container_filename="script.sh", file_content=CONTENT)
    heredoc_file(
        builder=builder,
        container_filename="delimiters.txt",
        file_content=DELIMITERS_CONTENT,
        run_delimiter="OUTER",
        file_delimiter="INNER",
    )
    builder.build()

    result = subprocess.run(
        ["docker", "run", "--rm", tag, "cat", "/work/script.sh"],
        check=True,
        capture_output=True,
        text=True,
    )
    assert result.stdout == CONTENT

    result = subprocess.run(
        ["docker", "run", "--rm", tag, "cat", "/work/delimiters.txt"],
        check=True,
        capture_output=True,
        text=True,
    )
    assert result.stdout == DELIMITERS_CONTENT
