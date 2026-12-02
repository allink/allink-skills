---
name: setup
description: Set up or check the tools that allink's skills need (Homebrew, uv, poppler, LibreOffice, Chrome, Anthropic's docx skill) and the allink plugin's auto-update. Use this skill when the user asks to set up, install, check or repair the allink skills or plugin ("set up the allink skills", "is my allink setup OK?", "the menu skill says pdftoppm is missing"), right after the allink plugin was installed, or when another allink skill finds that a tool it needs is missing.
---

# allink setup

Brings a Mac to the point where every allink skill runs, and can be re-run at any time as a check.
Nothing is installed without telling the user first: list what is missing, then install it once
they agree.

This file is also the first-time setup: the README's paste-in prompt has Claude fetch it from
GitHub before the plugin exists. So step 0 installs the plugin, and the steps after it don't rely
on any allink skill being loaded.

## 0. The allink plugin

Skip this step if `allink:` skills are available in this session.

If the `claude` command works, install the plugin with it:

```bash
claude plugin marketplace add allink/allink-skills
```

```bash
claude plugin install allink@allink-skills
```

If there is no `claude` command (desktop app only), add these two keys to `~/.claude/settings.json`
instead, merged into what is already there (create the file if it doesn't exist). Claude Code
fetches the plugin at the next start:

```json
"extraKnownMarketplaces": {
  "allink-skills": {
    "source": { "source": "github", "repo": "allink/allink-skills" },
    "autoUpdate": true
  }
},
"enabledPlugins": { "allink@allink-skills": true }
```

Either way the skills load only in a new session or after `/reload-plugins`. Carry on with the
steps below in this session regardless.

## 1. Check what is there

Run the checks in one go and show the result as a short table (tool, found/missing, what it is for):

```bash
command -v brew; command -v uv; command -v pdftoppm
command -v soffice || ls -d /Applications/LibreOffice.app
ls -d "/Applications/Google Chrome.app" /Applications/Chromium.app 2>/dev/null; echo "CHROME=$CHROME"
```

| Tool | Needed by |
|---|---|
| Homebrew (`brew`) | installing everything else |
| `uv` | every Python script in every skill |
| poppler (`pdftoppm`, `pdfinfo`, `pdftotext`, …) | reading and comparing PDFs (both skills) |
| LibreOffice (`soffice`) | rendering Word files to compare them (`indesign-to-word-template`) |
| Chrome or Chromium | printing the rebuilt pages to PDF (`translate-pdf-layout`) |
| Anthropic's `docx` skill | validating Word files (`indesign-to-word-template`) |

For the `docx` skill, look at the skills available in this session: `anthropic-skills:docx` or
`document-skills:docx` both count.

On Linux, use the system package manager instead of Homebrew (for example
`apt install poppler-utils libreoffice chromium`, and uv from https://docs.astral.sh/uv/).

## 2. Homebrew, if missing

The Homebrew installer asks for the Mac password, so you cannot run it. Ask the user to open the
Terminal app and run:

```bash
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
```

Tell them that at the end it prints two or three lines starting with `echo` or `eval` under
"Next steps", and that they must run those too. Wait until they confirm, then check
`/opt/homebrew/bin/brew --version`. If `brew` is still not on your PATH, call it by that full path
for the rest of the setup.

## 3. Install what is missing

Leave out what is already there. The two apps are large downloads, so name them before starting.

```bash
brew install uv poppler
```

```bash
brew install --cask libreoffice google-chrome
```

If Chrome cannot be installed (no admin rights, company policy), use Playwright's Chromium instead
and tell the user to keep the printed path:

```bash
uvx playwright install chromium
```

The `translate-pdf-layout` scripts find it through the `CHROME` environment variable.

If the `docx` skill is missing:

```bash
claude plugin marketplace add anthropics/skills
```

```bash
claude plugin install document-skills@anthropic-agent-skills
```

If there is no `claude` command, add the same kind of keys as in step 0 to `~/.claude/settings.json`:
`"anthropic-agent-skills": {"source": {"source": "github", "repo": "anthropics/skills"}}` under
`extraKnownMarketplaces`, and `"document-skills@anthropic-agent-skills": true` under `enabledPlugins`.

## 4. Fetch the Python packages once

The skills never `pip install`; `uv` fetches packages into its own cache. Fetch them now so the
first real job doesn't wait, and so a broken package shows up here rather than mid-job:

```bash
uv run --no-project --with fonttools --with freetype-py --with pillow --with uharfbuzz --with pypdf --with defusedxml --with lxml python -c "import fontTools, freetype, PIL, uharfbuzz, pypdf, defusedxml, lxml; print('python packages ok')"
```

## 5. Auto-update

Check `~/.claude/settings.json` for `extraKnownMarketplaces` → `allink-skills` → `"autoUpdate": true`.
If it is missing, offer to turn it on. The user can do it themselves with `/plugin` → **Marketplaces**
→ `allink-skills` → enable auto-update, or you add the key with their OK, keeping the rest of the
file as it is:

```json
"extraKnownMarketplaces": {
  "allink-skills": {
    "source": { "source": "github", "repo": "allink/allink-skills" },
    "autoUpdate": true
  }
}
```

With auto-update on, new and changed allink skills arrive by themselves; they load in the next
session or after `/reload-plugins`.

## 6. Wrap up

Run the checks from step 1 again and show the final table. Then tell the user, briefly:

- Fonts are not part of the plugin. They are licensed; keep them where they normally are and give
  Claude the folder when a job needs them.
- They don't call the skills by name: describing the task is enough ("make this InDesign menu
  editable in Word", "translate this menu PDF into French, same layout").
- If the plugin was installed in this session, its skills load after `/reload-plugins` or in a new
  session. Then `/skills` should list the `allink:` skills.
