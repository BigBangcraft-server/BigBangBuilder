[Home](../../README.md) · [Português](../pt-BR/checks.md)

# Verification and troubleshooting

The examples come from BigBangBuilder 1.0.0-rc1 on Ubuntu 24.04.5 LTS x86-64. The figures below summarize local tests on 15 December 2026. They describe specific builds, clients and worlds. They are not performance promises for other hardware.

## Verify your download

Get the repository as a ZIP or clone it. Run these commands from the extracted root on Linux.

```bash
cd showcase
sha256sum -c SHA256SUMS
unzip -t fabric/valdoria-r3.zip
unzip -t paper/valdoria-r3.zip
```

Expect every entry to return `OK` and both archives to pass. An individual checksum can also be compared against the [**build index**](../../showcase/index.json). The city manifests list the uncompressed schematic hash for each region. Base, Fabric and Paper exports may differ at the byte level. Always compare against the matching column and file.

## What the tests covered

| Scope | Observed result |
| --- | --- |
| Linux installation | Fresh offline install, 32 Python dependencies, 144 manifest entries verified, invalid package rejected, rollback and project preservation exercised. |
| MCP | 78 advertised tools. Codex CLI 0.174.0 and Claude Code 2.1.347 shared a test project over local stdio with separate client queues. No model requests were needed. |
| Base schematics | All five regenerated exports matched the original SHA-256 values. The workshop gate also produced 60 occupied blocks in both examples. |
| Center, revision 5 | Six paths per server. All 12 walks succeeded. Each saved world matched its own 9,791-block target variant after restart. |
| Four architectural studies | 11 furnished interiors, 25 named routes per server and 50 successful game walks combined. |
| Valdória r3 | 64 sectors per platform, 309 geometric routes, 112 boundaries, 172 rooms and eight physical corner walks per server. |
| Recovery | 35 manual changes in a disposable city copy remained intact. The other 29 sectors were checked independently. Reconciliation reproduced the original archive. |

A successful geometric route checks the model. A walk requires the game client. A saved-world comparison checks persistence. The visual review was qualitative. No per-build score is claimed.

## Common problems

| Symptom | What to inspect |
| --- | --- |
| Client lists no tools | Check absolute paths, virtual environment and stdio. Keep logs on stderr. Restart the client after changing its registration. |
| `No verified isolation backend` | Verify bubblewrap and user namespaces on Linux. Use the declarative example until isolation works. Never run an untrusted generator directly. |
| Wrong blocks or no textures | Confirm `BBB_JAR` points to the 1.21.1 client, inspect registry and variant substitutions, then render again. |
| A revision is rejected | Use `project_resume` to find the latest parent, compare changes, then submit a revised edit under a fresh key. |
| `REGION_CONFLICT` | Preserve the changed sector. Inspect the child project and its receipt. Resume unaffected regions separately. |
| Something floats or is buried | Check the schematic offset and whether the import tool already applied it. Check support in the terrain capture. |
| Preview blocked | Verify destination, revision, approvals, loaded neighbors and material limits. If the world changed, compare before preparing a new preview. |

For a bug report, include the RC version, OS, tool name, target catalog, expected result, actual result and a minimal example. Remove usernames, local paths, chat, player data, tokens and private server details.

---

[Setup](setup.md) · [Workshop](workshop.md) · [Gallery](gallery.md) · [Valdória](city.md) · [Servers](servers.md) · [MCP](mcp.md) · [Verification](checks.md)
