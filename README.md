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

## AMD64 v3

The workflow builds three variants in parallel through the main `recipe.yml`:
`amd64`, `arm64` and `amd64-v3`. The workflow publishes separate GHCR
packages named `gnome-amd64`, `gnome-arm64` and `gnome-amd64-v3`,
using the same branch or release tags. The usual `gnome` package retains
its multi-architecture tag for standard AMD64 and ARM64.

The v3 build first builds a reference image and inventories its installed
packages. It rebuilds selected Debian sources using the settings in
`recipes/amd64-v3.json`. The workflow then derives a VIB recipe from
`recipe.yml`, adding a final stage that runs
`modules/amd64-v3-install.yml` with the rebuilt packages. Pull requests
build the variants without publishing them.

The v3 image requires an x86-64-v3 capable CPU. Matching source versions
must be available from the configured Debian repositories. Large builds
can exceed hosted runner limits. Rebuilt packages are copied into an
image layer during the VIB stage.

PGO and BOLT require package-specific training. The `profiles` setting
supports a `pgo_train` command and a `bolt_package` command, which receives
the output deb as `$1`. No training profiles are configured by default.

The source list includes Mesa, GNOME Shell, Mutter, GTK, GJS, GLib,
graphics and input libraries, PipeWire, ALSA, and text rendering libraries.
Only installed AMD64 binaries with matching Debian source versions are
replaced. Each source is built in a disposable container. Some packages may
ignore compiler flags or already use runtime-optimized code. Gaming gains
depend on which libraries the game actually loads, including its Steam runtime. The Debian kernel remains the one
provided by the base image. Kernel optimization requires a separate build
and boot-validation workflow covering modules, initramfs and signing.
