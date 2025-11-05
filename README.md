# videoupload

Flask app to upload and view videos

## Windows XP virtual machine helper

This repository now includes a small helper script for launching Windows XP in
software-emulated mode using QEMU. The script lives at `virtual_machine.py` and
can be executed with Python:

```bash
python virtual_machine.py /path/to/windows-xp.iso --disk /path/to/disk.qcow2
```

Key features:

* Forces QEMU to use the TCG software accelerator so it runs on machines
  without hardware virtualisation support.
* Supports attaching an existing disk image (`--disk`) and toggling networking
  with `--no-network`.
* Provides convenience flags for configuring memory size, CPU count, boot
  order, and headless operation.

Make sure QEMU is installed on your system and that `qemu-system-i386` is
available in your `PATH`. Create a disk image before first boot with a command
such as:

```bash
qemu-img create -f qcow2 /path/to/disk.qcow2 10G
```
