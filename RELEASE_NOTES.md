# Minecraft Playden Packager v2.0.0 — draft release notes

This is a prepared release candidate. No v2.0.0 tag or public release has been
created. The planned downloads are a Windows x64 portable ZIP and Linux x86_64
AppImage from one verified source commit. macOS remains experimental,
source-only and physically unverified. The GUI is bundled in these binaries; the
CLI is available from a source installation.

## Changes since the last public stable release (v0.1.0)

- Metadata-driven Vanilla and Fabric packaging covers modern and selected older
  Minecraft formats, structured and legacy arguments, inherited metadata,
  assets, logging, Windows x64 Java runtime selection and native dependencies.
  Missing Windows runtimes may download by default; the game client must already
  be installed. Offline/no-download controls remain available.
- Automatic Fabric preparation pre-remaps supported packages without starting
  Minecraft or Wine. It requires an installed host-native full JDK 17+ with
  `jdk.compiler`; the packager does not bundle or download that host JDK.
- Java 8 packages use a dedicated launch adapter and generated recipe/command.
  Playden folder recipes, controller mappings and default or custom PNG artwork
  are packaged with the game. A recent Playden build with folder recipe support
  is needed for automatic import of these settings; older builds need manual
  configuration. Controller mappings can be disabled for controller mods.
- Playden-specific JVM defaults omit ZGC, which was isolated as a launch-failure
  trigger in a tested Vanilla 26.2 configuration; explicit user JVM options
  remain intact. This does not certify every 26.x release on PS5.
- The GUI can send validated packages to a paired PS5 receiver over a private
  LAN, targeting internal import storage or an explicit USB0 destination.
  Transfers use private staging, hashes and receiver readback, refuse existing
  destination names, and report progress, speed, ETA and cancellation. A missing
  final receipt needs inspection before retry because publication may have
  completed. Package data is authenticated but not encrypted; use a trusted LAN.
- Receiver Manager offers explicit Start/Stop, six-digit pairing and encrypted
  startup credentials. The GUI binaries bundle a manifest-verified, exact-source
  PS5 receiver ELF and can deploy it through an already running compatible PS5
  ELF loader without a host PS5 SDK, `socat` or `plink.exe`. The loader remains
  an external prerequisite. The CLI offers `transfer-ps5 --start-receiver` from
  source; encrypted startup needs its documented optional dependencies.
- USB queue copying, privacy cleanup, output retention, package validation and
  compatibility warnings remain available. Source and frozen build gates check
  contents, provenance, credentials, tests, types and SHA-256 integrity.
- The desktop build now pins Pillow 13.0.0 for artwork validation after a
  dependency security audit of the previous pin.

## Install and use

After publication, download the appropriate file and `SHA256SUMS` from the
[GitHub releases page](https://github.com/isaacm0880/Minecraft-Playden-Packager/releases):

| Host | Planned artifact |
| --- | --- |
| Windows x64 | `Minecraft-Playden-Packager-v2.0.0-Windows-x64.zip` |
| Linux x86_64 | `Minecraft-Playden-Packager-v2.0.0-Linux-x86_64.AppImage` |

Extract the complete Windows folder before running `MinecraftPlaydenPackager.exe`.
On Linux, make the AppImage executable and use a graphical x86_64 desktop with
glibc 2.36 or newer; `APPIMAGE_EXTRACT_AND_RUN=1` is available where FUSE cannot
mount it. Compare the download's SHA-256 with `SHA256SUMS`. Matching hashes check
integrity, not publisher identity. See [installation](docs/INSTALLATION.md),
[usage](docs/USAGE.md), [PS5 LAN transfer](docs/PS5_LAN_TRANSFER.md) and
[Receiver Manager](docs/PS5_RECEIVER_MANAGER.md).

## Compatibility and known limits

The [compatibility record](docs/COMPATIBILITY.md) distinguishes packaging tests
from physical PS5 results. Confirmed configurations include Vanilla 1.16,
Vanilla 1.20.1 startup, Vanilla 26.3, Fabric 1.14.4/1.16 with Loader 0.20.1,
reported Fabric 1.17.1/1.18.2 with loader versions not recorded, prepared
Fabric 1.20.1/Loader 0.20.1 startup and Fabric 26.3/Loader 0.20.1.
Startup-only evidence does not establish world loading or every mod combination.
Vanilla 1.0 is partially compatible: gameplay and controller input work with its
Java2D workaround, but its menu flashes and audio is inaudible; world reload is
unconfirmed. Forge launch packaging is blocked; NeoForge and Quilt are unsupported.
Older or unlisted Minecraft versions remain best-effort unless individually
confirmed. Hotwire works with a manual staged-mod installation workaround in the
[README](README.md#known-limitations-and-workarounds); other recommended mods are
not implied to have verified Playden compatibility.

A physical PS5 test of receiver source `b05c77d` confirmed automatic deployment,
authentication, internal-storage transfer and publication, temporary cleanup and
authenticated shutdown. USB0 and cancellation have not been physically retested.
Native Windows/Linux candidate builds and fresh exact-source artifact inspection
must be completed before publication. Previously successful Minecraft gameplay
checks need not be repeated solely for this desktop release.

The receiver service does not provide Microsoft sign-in or game authentication,
and the packager does not provide Minecraft clients or install Playden or the PS5
ELF loader. Privacy cleanup covers known sensitive files, so inspect packages
before sharing. Report issues without attaching credentials, worlds, client files
or populated packages.

## Distribution and provenance

The packager's own code is MIT licensed; bundled components keep their own
licences. The PS5 receiver may link GPLv3-or-later PS5 Payload SDK startup code.
The binary bundle includes the SDK GPL text and receiver notice, but the exact
corresponding-source delivery must be confirmed before public distribution.
Qt/PySide and other frozen dependency notices were inventoried; the AppImage
runtime's notice texts are included in the next candidate, while exact-build
LGPL relinking obligations still require final confirmation. The maintainer
confirmed the Playden developer's permission to
modify the separate Packager logo. The Minecraft identifier comes from
SteamGridDB icon 102923 and is not the application logo; its redistribution
permission, the Minecraft background's origin, and the loader identifiers'
rights still require confirmation. See
[third-party notices](THIRD_PARTY.md) and [release provenance](docs/RELEASE.md).
