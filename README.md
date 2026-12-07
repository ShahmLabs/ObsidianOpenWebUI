# Local Obsidian and Open WebUI

Obsidian uses the Vault Assistant community plugin and the existing Ollama service at `http://127.0.0.1:11434`. The configured model is `DavidAU/Qwen3.8-27B-Turbo-Fable-Cold-Fusion:iq4_xs`. The plugin keeps its index on disk and sends selected note excerpts to the configured local provider.

Use the Windows user environment variable `OBSIDIAN_VAULT` to locate the live vault from a native harness. In an existing PowerShell process, read it with `[Environment]::GetEnvironmentVariable('OBSIDIAN_VAULT', 'User')`. Read and write ordinary Markdown under that directory. Use `http://127.0.0.1:11434/v1` for OpenAI-compatible clients or the server root for Ollama-native clients. Use the deployed Ollama address reachable from the client when the harness runs outside Windows.

The live vault is `O:\Vault` on a dedicated NTFS VHDX. The **Mount Obsidian Vault** task attaches it at startup. The **Compact Obsidian Vault** task checks hourly and compacts when 1 GB or less remains. NTFS compression preserves note content and compresses new files created in compressed folders. Large incompressible files can fill the volume, at which point Windows rejects writes that need more space. The initial vault at `D:\AI\Obsidian` is a migration backup.

Open WebUI has an **Interactive Panels** tool attached to the two local models. It displays sortable charts, filterable comparisons, slider calculators, progress checklists, and flashcards in the chat. Try “Build a weekend trip lab with a cost chart, a transport comparison, a lodging calculator, a packing checklist, and two flashcards.” Panel controls keep their state while the embed is open. Open WebUI uses Artifacts for custom interactive HTML and KaTeX for chat math.

Publish changes to the tool and model guidance with `.\Publish-OpenWebUIPanels.ps1`. For a deployment readback, run `Get-Content -Raw .\open-webui-rendering.py | docker exec -i open-webui python - --check`.
