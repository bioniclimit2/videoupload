"""Utility for launching Windows XP virtual machines using software emulation.

This module provides a small command line interface that wraps the QEMU
emulator.  It ensures that the emulator runs in software (TCG) mode so it can
operate on systems without hardware virtualisation extensions and includes
helpers to validate command line arguments.
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, List, Optional


DEFAULT_MEMORY_MB = 512
DEFAULT_CPUS = 1
DEFAULT_BOOT_ORDER = "dc"
DEFAULT_MACHINE = "pc"


@dataclass
class VMConfig:
    """Configuration describing a Windows XP virtual machine run."""

    iso_path: Path
    disk_path: Optional[Path] = None
    memory_mb: int = DEFAULT_MEMORY_MB
    cpus: int = DEFAULT_CPUS
    boot_order: str = DEFAULT_BOOT_ORDER
    machine: str = DEFAULT_MACHINE
    headless: bool = False
    enable_network: bool = True
    qemu_binary: str = "qemu-system-i386"

    def validate(self) -> None:
        """Validate paths and numeric values in the configuration.

        Raises:
            ValueError: If any of the configuration values is invalid.
        """

        if self.memory_mb <= 0:
            raise ValueError("Memory must be a positive integer of megabytes")
        if self.cpus <= 0:
            raise ValueError("CPU count must be a positive integer")
        if not self.boot_order or any(c.lower() not in {"a", "c", "d"} for c in self.boot_order):
            raise ValueError("Boot order must only contain the letters A, C or D")
        if not self.iso_path.exists():
            raise ValueError(f"ISO image not found: {self.iso_path}")
        if self.disk_path and not self.disk_path.exists():
            raise ValueError(
                f"Virtual disk not found: {self.disk_path}. "
                "Create it with `qemu-img create -f qcow2 <path> 10G`."
            )


def build_qemu_command(config: VMConfig, extra_args: Optional[Iterable[str]] = None) -> List[str]:
    """Return the command used to launch QEMU with the supplied configuration."""

    config.validate()

    command = [
        config.qemu_binary,
        "-m",
        str(config.memory_mb),
        "-smp",
        str(config.cpus),
        "-machine",
        f"{config.machine},accel=tcg",
        "-boot",
        config.boot_order,
        "-cdrom",
        str(config.iso_path),
        "-vga",
        "std",
    ]

    if config.disk_path:
        command.extend(["-hda", str(config.disk_path)])

    if config.headless:
        command.extend(["-display", "none", "-serial", "mon:stdio"])

    if config.enable_network:
        command.extend(["-nic", "user"])
    else:
        command.extend(["-nic", "none"])

    if extra_args:
        command.extend(extra_args)

    return command


def ensure_qemu_available(binary: str) -> None:
    """Exit the program with an error if the QEMU binary cannot be found."""

    if shutil.which(binary) is None:
        print(
            "Error: QEMU binary not found. Install QEMU or provide the path using "
            "--qemu-binary.",
            file=sys.stderr,
        )
        sys.exit(2)


def parse_arguments(argv: Optional[Iterable[str]] = None) -> argparse.Namespace:
    """Parse the command line arguments."""

    parser = argparse.ArgumentParser(description="Launch a Windows XP ISO in QEMU software mode.")
    parser.add_argument("iso", type=Path, help="Path to the Windows XP installation ISO.")
    parser.add_argument(
        "--disk",
        type=Path,
        help=(
            "Optional path to a QEMU disk image (qcow2/raw). "
            "Create beforehand with `qemu-img create`."
        ),
    )
    parser.add_argument(
        "--memory",
        type=int,
        default=DEFAULT_MEMORY_MB,
        help=f"Amount of RAM in MB to allocate to the VM (default: {DEFAULT_MEMORY_MB}).",
    )
    parser.add_argument(
        "--cpus",
        type=int,
        default=DEFAULT_CPUS,
        help=f"Number of virtual CPUs to expose (default: {DEFAULT_CPUS}).",
    )
    parser.add_argument(
        "--boot",
        default=DEFAULT_BOOT_ORDER,
        help=(
            "Boot order passed to QEMU's -boot argument (default: dc). "
            "Use a combination of A (floppy), C (disk), D (CD-ROM)."
        ),
    )
    parser.add_argument(
        "--headless",
        action="store_true",
        help="Run without a graphical window (enables serial console on stdout).",
    )
    parser.add_argument(
        "--no-network",
        action="store_true",
        help="Disable networking for the guest.",
    )
    parser.add_argument(
        "--qemu-binary",
        default="qemu-system-i386",
        help="Path to the QEMU binary to use (default: qemu-system-i386).",
    )
    parser.add_argument(
        "--extra-arg",
        action="append",
        default=[],
        help="Additional arguments to append to the QEMU command (can be repeated).",
    )

    return parser.parse_args(argv)


def run_from_cli(argv: Optional[Iterable[str]] = None) -> int:
    """Entry point for command-line execution."""

    args = parse_arguments(argv)
    ensure_qemu_available(args.qemu_binary)

    config = VMConfig(
        iso_path=args.iso,
        disk_path=args.disk,
        memory_mb=args.memory,
        cpus=args.cpus,
        boot_order=args.boot,
        headless=args.headless,
        enable_network=not args.no_network,
        qemu_binary=args.qemu_binary,
    )

    command = build_qemu_command(config, args.extra_arg)
    try:
        subprocess.run(command, check=True)
    except subprocess.CalledProcessError as exc:
        print(f"QEMU exited with error code {exc.returncode}", file=sys.stderr)
        return exc.returncode
    except FileNotFoundError:
        # This should not happen thanks to ensure_qemu_available but is retained for safety.
        print("QEMU binary could not be executed.", file=sys.stderr)
        return 2

    return 0


def main() -> None:
    """Wrapper used by setuptools entry points or python -m execution."""

    sys.exit(run_from_cli())


if __name__ == "__main__":
    main()
