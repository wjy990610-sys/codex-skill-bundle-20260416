# Codex Skill Bundle

This folder is a shareable Codex skill package for Windows. It is meant to help another computer reproduce the skill files visible on this machine with one install step.

Included:

- `payload/`
  The actual skill files, arranged to match their original install paths.
- `SKILL_CATALOG.md`
  A full list of skills, descriptions, source groups, and install paths.
- `manifest.json`
  A machine-readable index of every bundled skill.
- `install.bat`
  Double-click entry point for friends.
- `install.ps1`
  The real installer that performs backup + copy.
- `tools/build_bundle.ps1`
  Rebuilds the bundle from the current machine if you want a fresh export later.

Install steps for your friend:

1. Extract the whole folder.
2. Double-click `install.bat`.
3. Restart Codex after the installer finishes.
4. Reconnect GitHub, Gmail, Notion, and Slack inside Codex if those plugin skills are needed.

GitHub usage:

- If this bundle is shared as a GitHub repository, your friend can use GitHub's "Download ZIP" button or run `git clone`.
- After downloading or cloning, they only need to open the folder and run `install.bat`.

Safety notes:

- The installer does not delete existing skills.
- If a target file or directory already exists, the installer backs it up first to `%USERPROFILE%\codex-skill-bundle-backups\<timestamp>\...`.
- This bundle reproduces skill files and plugin skill cache content. It does not copy account sessions, connector auth, or other private machine state.
