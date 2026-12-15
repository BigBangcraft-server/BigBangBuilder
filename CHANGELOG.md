# BigBangBuilder release history

## 1.0.0-rc1 · 2026-12-15

- Added a local procedural SDK, isolated Python execution on Linux and a C++17 voxel compiler.
- Added editable regional city manifests, terrain snapshots, preserved footprints and partial reassembly.
- Added component dependencies, parameter changes with manual patches, model inspection and perspective views.
- Added local selection commands for Fabric 1.21.1 and Paper 26.3 and an offline-capable installation workflow with integrity checks.
- Added a checked component cache, offline per-target city exports and an offline blind comparison form.
- Added optional Docker profiles for SDK isolation and declarative headless MCP.
- Linux x86-64 is the tested host. Linux ARM64 and Windows x64 native tools passed emulated smoke tests. Both macOS targets are cross-builds only. See the platform table in the guide.

## 0.2

Introduced the shared local project workflow, protocol v2, destination-specific palettes, lab inspection and publication controls. Existing projects should be backed up before migration.
