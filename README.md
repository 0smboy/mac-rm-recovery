# macos-rm-recovery

A Claude/Antigravity coding assistant skill to help recover from an accidental `rm -rf` on macOS using APFS local Time Machine snapshots.

## Features

- **Triage Damage**: Quickly assess what has been deleted vs. what survived (TCC/SIP protected files).
- **Mount Local Snapshots**: Step-by-step instructions on mounting APFS local snapshots, navigating common pitfalls like TCC/Full-Disk-Access permissions.
- **Non-destructive Restore**: Safe, no-clobber restoration using `rsync` and `cp`.
- **Authoritative Diff**: Uses the included `snapshot_diff.py` script to diff the snapshot with the live directory and identify all missing files.

## Installation / Usage

To share or use this skill, simply place this folder into your Claude/Antigravity skills directory:

```bash
mkdir -p ~/.claude/skills
git clone https://github.com/0smboy/mac-rm-recovery.git ~/.claude/skills/macos-rm-recovery
```

Once installed, your coding assistant will automatically load the skill and know how to perform time-critical recoveries when needed.

## License

MIT
