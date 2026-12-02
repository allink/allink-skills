# allink skills for Claude Code

A Claude Code plugin with allink's shared skills. New skills are added to the same plugin, so installing once is enough.

| Skill | What it does |
|---|---|
| `allink:indesign-to-word-template` | Turns an InDesign layout (IDML + PDF + fonts) into a Word template (`.dotx`) that non-designers can edit |
| `allink:translate-pdf-layout` | Translates a designed PDF (menu, wine card, price list …) and rebuilds it on the same grid with the same fonts |
| `allink:setup` | Installs or checks the tools the skills need, and turns on auto-update |

You don't call them by name: describe the task ("make this InDesign menu editable in Word", "translate this menu PDF into French, same layout") and Claude picks the skill.

## Install

### Quick setup: paste this into Claude Code

Open Claude Code (terminal or the desktop app's Code tab) and send:

```text
Set up the allink Claude Code skills on this Mac: fetch https://raw.githubusercontent.com/allink/allink-skills/main/plugins/allink/skills/setup/SKILL.md with curl and follow it step by step.
```

Claude installs the plugin, checks which tools are missing, installs them once you agree and turns on auto-update. The only step it hands to you is Homebrew, if you don't have it yet, because its installer asks for your Mac password. When it's done, start a new session.

Later, "check my allink setup" runs the same steps again as a check.

### By hand

#### 1. Add the marketplace and install the plugin

In a terminal:

```bash
claude plugin marketplace add allink/allink-skills
```

```bash
claude plugin install allink@allink-skills
```

The plugin is installed for your user, so it is available in every project, in the terminal and in the desktop app's Code tab.

#### 2. Turn on auto-update (one time)

Auto-update is off by default for marketplaces that aren't Anthropic's. In Claude Code, run `/plugin`, open the **Marketplaces** tab, select `allink-skills` and enable auto-update.

From then on, new and changed skills arrive on their own: Claude Code checks in the background during a session, and they load with `/reload-plugins` or in the next session. To update by hand:

```bash
claude plugin update allink@allink-skills
```

#### 3. Install the tools the skills use

If you don't have Homebrew yet, install it first (it asks for your Mac password):

```bash
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
```

At the end it prints two or three lines starting with `echo` or `eval`: run them, so the `brew` command works in new terminal windows. Then:

```bash
brew install poppler uv
```

```bash
brew install --cask libreoffice google-chrome
```

Leave out an app you already have. There is no `pip install`: the skills run their Python scripts through `uv`, which fetches the packages it needs the first time.

`indesign-to-word-template` also relies on Anthropic's `docx` skill. It is usually already there as `anthropic-skills:docx`. If `/skills` doesn't list it:

```bash
claude plugin marketplace add anthropics/skills
```

```bash
claude plugin install document-skills@anthropic-agent-skills
```

#### 4. Check it works

Start a new Claude Code session and run `/skills`: the `allink:` skills should be listed.

## Good to know

- **Fonts are not in this repo.** They are licensed; keep them where you normally do and tell Claude the folder.
- **Translations are kept as local git repos** in a `translations/` folder (Claude asks where on the first job). They hold client material, so never add a remote.
- **Client content stays unchanged.** Both skills list typos and inconsistencies in the source instead of fixing them, so they can be passed on to the client.

## Adding or changing a skill (maintainers)

1. Add a folder under `plugins/allink/skills/<skill-name>/` with a `SKILL.md`.
2. Check the manifests:

   ```bash
   claude plugin validate .
   ```

3. Commit and push. Don't add a `version` to `plugin.json`: without it every push counts as an update, with it users only get changes when the number changes.
