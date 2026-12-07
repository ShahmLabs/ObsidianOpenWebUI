# Local Obsidian and Open WebUI

Obsidian uses the Vault Assistant community plugin and the existing Ollama service at `http://127.0.0.1:11434`. The configured model is `DavidAU/Qwen3.8-27B-Turbo-Fable-Cold-Fusion:iq4_xs`. The plugin keeps its index on disk and sends selected note excerpts to the configured local provider.

Use the Windows user environment variable `OBSIDIAN_VAULT` to locate the live vault from a native harness. In an existing PowerShell process, read it with `[Environment]::GetEnvironmentVariable('OBSIDIAN_VAULT', 'User')`. Read and write ordinary Markdown under that directory. Use `http://127.0.0.1:11434/v1` for OpenAI-compatible clients or the server root for Ollama-native clients. Use the deployed Ollama address reachable from the client when the harness runs outside Windows.

The live vault is `O:\Vault` on a dedicated NTFS VHDX. The **Mount Obsidian Vault** task attaches it at startup. The **Compact Obsidian Vault** task checks hourly and compacts when 1 GB or less remains. NTFS compression preserves note content and compresses new files created in compressed folders. Large incompressible files can fill the volume, at which point Windows rejects writes that need more space. The initial vault at `D:\AI\Obsidian` is a migration backup.

Open WebUI uses its built-in Artifacts preview for self-contained interactive HTML and KaTeX for chat math. Try “Make a compound-interest calculator with sliders as an interactive artifact, then show the equation in the chat.” The model instructions apply to the two current local models. Ordinary replies stay in Markdown. For a local deployment readback, run `Get-Content -Raw .\open-webui-rendering.py | docker exec -i open-webui python - --check`.
