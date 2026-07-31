# July31 Egis Demo — Revit Family Rename

A Streamlit prototype that renames Autodesk Revit family files (`.rfa`) in a local folder by replacing spaces, dashes, and hyphens with underscores. Optionally, [Claude](https://www.anthropic.com/) reviews the proposed rename plan before you apply changes.

## Features

- Scan a folder for `.rfa` files (top-level only)
- Preview old → new names with conflict detection (no silent overwrites)
- Optional Claude summary of the rename plan via the Anthropic API
- Apply renames in place in the original folder

**Example:** `Door - Exterior.rfa` → `Door_Exterior.rfa`

## Project layout

```
app.py              # Streamlit UI
rename_logic.py     # Scan, normalize names, apply renames
claude_client.py    # Anthropic Claude API wrapper
requirements.txt
.env.example        # Template for ANTHROPIC_API_KEY
sample_families/    # Dummy .rfa files for a quick local test
```

## Requirements

- Python 3.10+
- An [Anthropic API key](https://console.anthropic.com/) (optional for renaming; required for **Ask Claude**)

## Setup

```bash
git clone https://github.com/Hoda-Ganji/July31EgisDemo.git
cd July31EgisDemo
pip install -r requirements.txt
```

Copy the env template and add your key (do not commit `.env`):

```bash
cp .env.example .env
```

Edit `.env`:

```
ANTHROPIC_API_KEY=sk-ant-your-key-here
```

## Run

```bash
streamlit run app.py
```

Open the local URL shown in the terminal (usually http://localhost:8501).

1. Enter the absolute path to a folder that contains `.rfa` files.
2. Click **Scan** to preview proposed renames.
3. Optionally click **Ask Claude** for a short validation summary.
4. Click **Apply renames** to rename files in that folder.

### Quick test with sample files

Use the included `sample_families` folder (path depends on where you cloned the repo), for example:

```
C:\path\to\July31EgisDemo\sample_families
```

## Notes

- Only `.rfa` basenames are changed; other file types and subfolders are ignored.
- Conflicts (duplicate targets or an existing file with the new name) are skipped, not overwritten.
- Claude does not invent names — the underscore transform is deterministic; Claude only summarizes the plan.
- Keep API keys in `.env` or Streamlit secrets. Never commit secrets to GitHub.

## License

See [LICENSE](LICENSE).
