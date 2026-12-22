# Vanilla OS GNOME Image

Containerfile for building a Vanilla OS GNOME image.

This image is based on top of [`vanillaos/core`](https://github.com/Vanilla-OS/core-image/pkgs/container/core) and offers the default
Vanilla OS Desktop experience with GNOME.

## Build

```bash
vib build recipe.yml
podman image build -t vanillaos/gnome .
```

## Verify Image Build Provenance Attestation

All the image builds/pushes are attested for build provenance and integrity using the [attest-build-provenance](https://github.com/actions/attest-build-provenance) action. The attestations can be verified [here](https://github.com/Vanilla-OS/desktop-image/attestations) or by having the latest version of [GitHub CLI](https://github.com/cli/cli/releases/latest) installed in your system. Then, execute the following command:

```sh
gh attestation verify oci://ghcr.io/vanilla-os/gnome:latest --owner Vanilla-OS
```

## Image Customizations

- **NTsync** is configured to load at boot when supported by the kernel.
- **Btrfs compression** runs weekly for each user with a Btrfs home directory. It uses ZSTD level 3 where supported and skips files already reported as compressed.
- **ZRAM** uses ZSTD level 3 with a size based on half of the available RAM, capped at 8 GiB.
- **TRIM** is enabled through the systemd `fstrim.timer`.
- **Ananicy-Cpp** is built for the target architecture and runs as a system service using the pinned [CachyOS rules](https://github.com/CachyOS/ananicy-rules). Temporary build dependencies are cleaned up.
- **AppImage support** uses FUSE 3 with the existing Vanilla OS FUSE 2 compatibility bridge when available, or the FUSE 2 runtime library otherwise.
- **adw-gtk3** is installed as the default GTK 3 theme. First Setup preserves the theme for light and dark selections. A systemd timer installs the matching light and dark Flatpak theme extensions after boot.
- **Multi-architecture builds** use separate AMD64 and ARM64 artifacts. The workflow selects a matching base image when available and falls back to `latest` if it supports both architectures.
