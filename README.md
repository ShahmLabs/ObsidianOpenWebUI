# Local Obsidian and Open WebUI

Obsidian uses the Vault Assistant community plugin and the existing Ollama service at `http://127.0.0.1:11434`. The configured model is `DavidAU/Qwen3.8-27B-Turbo-Fable-Cold-Fusion:iq4_xs`. The plugin keeps its index on disk and sends selected note excerpts to the configured local provider.

Use the Windows user environment variable `OBSIDIAN_VAULT` to locate the live vault from a native harness. In an existing PowerShell process, read it with `[Environment]::GetEnvironmentVariable('OBSIDIAN_VAULT', 'User')`. Read and write ordinary Markdown under that directory. Use `http://127.0.0.1:11434/v1` for OpenAI-compatible clients or the server root for Ollama-native clients. Use the deployed Ollama address reachable from the client when the harness runs outside Windows.

The live vault is `O:\Vault` on a dedicated NTFS VHDX. The `\HomeLab\Applications\Obsidian\MountVault` task attaches it at startup. The `\HomeLab\Applications\Obsidian\CompactVault` task checks hourly and compacts when 1 GB or less remains. NTFS compression preserves note content and compresses new files created in compressed folders. Large incompressible files can fill the volume, at which point Windows rejects writes that need more space. The initial vault at `D:\AI\Obsidian` is a migration backup.

Open WebUI has an **Interactive Panels** tool attached to the two local models. It displays bar, line, donut, and scatter charts, filterable tables, slider calculators, wave graphs, forms, quizzes, progress checklists, and flashcards. The model can arrange them in tabs or stack them in reading order. Controls keep their state while the embed is open. The model can also use Mermaid for diagrams, Artifacts for custom interactive HTML, and KaTeX for chat math.

From [panels](panels), publish changes to the tool and model guidance with `.\Publish-OpenWebUIPanels.ps1`. For a deployment readback, run `Get-Content -Raw .\OpenWebUIRendering.py | docker exec -i open-webui python - --check`.

[Vault compaction](compaction) contains the Windows task installer, launcher and compression worker. Keep those files together.

Set OPENWEBUI_CONTAINER in PowerShell to select the Docker container for panel publishing. It defaults to open-webui. The vault scripts use the Windows user variable OBSIDIAN_VAULT and enforce the approved vault locations.
