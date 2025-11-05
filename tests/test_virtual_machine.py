"""Tests for the QEMU Windows XP launcher utility."""

from pathlib import Path
import sys

import pytest

sys.path.append(str(Path(__file__).resolve().parents[1]))

from virtual_machine import VMConfig, build_qemu_command  # noqa: E402


@pytest.fixture
def iso_path(tmp_path):
    path = tmp_path / "winxp.iso"
    path.write_bytes(b"fake-iso")
    return path


@pytest.fixture
def disk_path(tmp_path):
    path = tmp_path / "disk.qcow2"
    path.write_bytes(b"disk")
    return path


def test_build_command_includes_required_flags(iso_path):
    config = VMConfig(iso_path=iso_path)
    command = build_qemu_command(config)
    assert "-machine" in command
    machine_index = command.index("-machine") + 1
    assert command[machine_index] == "pc,accel=tcg"
    assert "-cdrom" in command
    cdrom_index = command.index("-cdrom") + 1
    assert command[cdrom_index] == str(iso_path)


def test_build_command_with_disk_and_network(iso_path, disk_path):
    config = VMConfig(iso_path=iso_path, disk_path=disk_path, enable_network=False)
    command = build_qemu_command(config, extra_args=["-usb"])
    assert "-hda" in command
    assert command[command.index("-hda") + 1] == str(disk_path)
    assert command[command.index("-nic") + 1] == "none"
    assert command[-1] == "-usb"


def test_validation_fails_for_missing_iso(tmp_path):
    config = VMConfig(iso_path=tmp_path / "missing.iso")
    with pytest.raises(ValueError):
        build_qemu_command(config)
