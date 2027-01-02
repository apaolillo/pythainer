# Copyright (C) 2027 Antonio Paolillo. All rights reserved.
# SPDX-License-Identifier: MIT
"""Unit tests for `heredoc_file`, which embeds a text file in the Dockerfile.

These tests verify the RUN instruction that the helper emits, for a content
given as a string and as a host file, and the errors it raises on invalid
arguments.
"""

from pathlib import Path

import pytest

from pythainer.builders import PartialDockerBuilder
from pythainer.builders import render_dockerfile_content as render_dockerfile
from pythainer.builders.utils import heredoc_file


def _render(builder: PartialDockerBuilder) -> str:
    """Render the Dockerfile text of the commands held by a partial builder."""
    return render_dockerfile("apt", builder._build_commands)  # pylint: disable=W0212


def test_content_is_embedded_as_is() -> None:
    """The content lands between the delimiters, without any change to its lines."""
    builder = PartialDockerBuilder()
    heredoc_file(
        builder=builder,
        container_filename="/home/${USER_NAME}/hello.sh",
        file_content='#!/bin/sh\n\necho "$HOME" \\\n    and more\n',
    )

    expected = (
        "RUN <<'PYTHAINER_RUN_EOF'\n"
        "cat > /home/${USER_NAME}/hello.sh <<'PYTHAINER_FILE_EOF'\n"
        "#!/bin/sh\n"
        "\n"
        'echo "$HOME" \\\n'
        "    and more\n"
        "PYTHAINER_FILE_EOF\n"
        "PYTHAINER_RUN_EOF\n"
    )
    assert _render(builder) == expected


def test_blank_lines_around_content_are_dropped() -> None:
    """Blank lines at both ends of the content are dropped; an empty content is allowed."""
    builder = PartialDockerBuilder()
    heredoc_file(builder=builder, container_filename="a.txt", file_content="\n\nline\n\n")
    heredoc_file(builder=builder, container_filename="empty.txt", file_content="")

    expected = (
        "RUN <<'PYTHAINER_RUN_EOF'\n"
        "cat > a.txt <<'PYTHAINER_FILE_EOF'\n"
        "line\n"
        "PYTHAINER_FILE_EOF\n"
        "PYTHAINER_RUN_EOF\n"
        "RUN <<'PYTHAINER_RUN_EOF'\n"
        "cat > empty.txt <<'PYTHAINER_FILE_EOF'\n"
        "PYTHAINER_FILE_EOF\n"
        "PYTHAINER_RUN_EOF\n"
    )
    assert _render(builder) == expected


def test_content_from_host_file(tmp_path: Path) -> None:
    """The content of a host file is read and embedded."""
    host_file = tmp_path / "fix.diff"
    host_file.write_text("--- a\n+++ b\n", encoding="utf-8")

    builder = PartialDockerBuilder()
    heredoc_file(builder=builder, container_filename="fix.diff", host_filename=host_file)

    assert "cat > fix.diff <<'PYTHAINER_FILE_EOF'\n--- a\n+++ b\nPYTHAINER_FILE_EOF\n" in _render(
        builder
    )


def test_exactly_one_source_is_required(tmp_path: Path) -> None:
    """Giving no content, or both a string and a host file, is an error."""
    builder = PartialDockerBuilder()
    with pytest.raises(ValueError):
        heredoc_file(builder=builder, container_filename="a.txt")
    with pytest.raises(ValueError):
        heredoc_file(
            builder=builder,
            container_filename="a.txt",
            file_content="text",
            host_filename=tmp_path / "a.txt",
        )


def test_delimiter_in_content_is_rejected() -> None:
    """A content line equal to a delimiter would end the here-document early."""
    builder = PartialDockerBuilder()
    with pytest.raises(ValueError):
        heredoc_file(
            builder=builder,
            container_filename="a.txt",
            file_content="before\nPYTHAINER_FILE_EOF\nafter\n",
        )


def test_custom_delimiters() -> None:
    """Other delimiters allow a content that has a line equal to a default one."""
    builder = PartialDockerBuilder()
    heredoc_file(
        builder=builder,
        container_filename="a.txt",
        file_content="before\nPYTHAINER_FILE_EOF\nafter\n",
        run_delimiter="OUTER",
        file_delimiter="INNER",
    )

    expected = (
        "RUN <<'OUTER'\n"
        "cat > a.txt <<'INNER'\n"
        "before\n"
        "PYTHAINER_FILE_EOF\n"
        "after\n"
        "INNER\n"
        "OUTER\n"
    )
    assert _render(builder) == expected


@pytest.mark.parametrize(
    ("run_delimiter", "file_delimiter"),
    [("SAME", "SAME"), ("", "INNER"), ("OUTER", "two words"), ("OUT'ER", "INNER")],
)
def test_invalid_delimiters_are_rejected(run_delimiter: str, file_delimiter: str) -> None:
    """The delimiters must be two different words, safe to write in the Dockerfile."""
    builder = PartialDockerBuilder()
    with pytest.raises(ValueError):
        heredoc_file(
            builder=builder,
            container_filename="a.txt",
            file_content="text",
            run_delimiter=run_delimiter,
            file_delimiter=file_delimiter,
        )
