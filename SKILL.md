---
name: macos-rm-recovery
description: Recover from an accidental rm -rf on macOS (e.g. rm -rf ~/ stopped by Ctrl-C) using APFS local Time Machine snapshots. Use IMMEDIATELY when a user reports accidentally deleting files/directories on macOS — local snapshots expire within ~24h, so this is time-critical. Covers damage triage, the sudo-is-not-enough TCC/Full-Disk-Access mount gotcha, authoritative snapshot diff, and non-destructive (no-clobber) restore.
---

# macOS Accidental-rm Recovery via APFS Local Snapshots

## When to Use

- User accidentally ran `rm -rf` on the wrong path on macOS (typo'd glob, unquoted `~`,
  wrong cwd) and interrupted it — or discovered files missing after the fact.
- Any "I just deleted something important on my Mac" report. Act within the hour:
  APFS local snapshots are taken ~hourly and expire after ~24h.
- NOT for: non-APFS volumes, files deleted weeks ago (use Time Machine backups on the
  external destination instead), or corrupted-but-present files.

## Procedure

Order matters. Snapshot check comes before damage inventory — the snapshot is the
perishable resource; the damage isn't going anywhere.

### 1. Stop the bleeding, check the recovery window (read-only, seconds)

```bash
tmutil listlocalsnapshots /        # hourly snapshots, e.g. com.apple.TimeMachine.2026-07-07-172619.local
tmutil destinationinfo             # is there also an external Time Machine disk?
```

Pick the newest snapshot dated BEFORE the incident. Verified live: snapshots at
12:26/13:26/15:26/16:28/17:26 existed for an incident at 17:50 — the 17:26 one held
the complete pre-incident state.

### 2. Triage the damage cheaply (read-only)

- Read the rm error output the user still has on screen. It reveals traversal position:
  - `Permission denied` → that file SURVIVED (root-owned blocked the unlink)
  - `Operation not permitted` → SIP/TCC-protected, survived (e.g. `~/Music`)
  - silence → deleted. Damage = everything readdir reached before Ctrl-C.
- Check the critical directories first (`.ssh`, keychains/secrets, active projects,
  shell dotfiles). A changed terminal prompt / language-version after the incident is
  a tell that `~/.config` (starship/mise/etc.) was hit.
- Do NOT trust a partial inventory as the loss list. The authoritative list comes from
  the snapshot set-diff in step 5 — in the live incident, partial checks found 4 losses;
  the set-diff found 16.

### 3. Mount the snapshot read-only — the TCC gotcha

```bash
mkdir -p /tmp/snap                                     # mountpoint MUST exist first
sudo mount_apfs -o ro -s <SNAPSHOT_NAME> /System/Volumes/Data /tmp/snap
```

Failure modes verified live, in order encountered:
- Non-root: `volume could not be mounted: Operation not permitted` → need sudo.
- **With sudo but terminal lacks Full Disk Access: SAME error.** sudo does not bypass
  TCC. Fix: System Settings → Privacy & Security → Full Disk Access → enable for the
  terminal app → fully quit and reopen the terminal → rerun. (Alternative without
  settings changes: Finder's "Enter Time Machine" GUI.)
- `No such file or directory` → the mountpoint dir wasn't created.
- Success prints nothing. Snapshot home is at `/tmp/snap/Users/<user>/`.

### 4. Restore non-destructively (no-clobber only)

Only additive commands — never overwrite what exists now (files created AFTER the
snapshot must survive the restore):

```bash
SNAP=/tmp/snap/Users/<user>
rsync -a --ignore-existing "$SNAP/.config/" ~/.config/   # adds missing, touches nothing existing
cp -an "$SNAP/<dir>" ~/                                  # -n = no clobber, for whole dirs
cp -n  "$SNAP/<file>" ~/                                 # for single files
```

Benign error (verified): `rsync: error: <path>: utimensat (2): Permission denied` on
root-owned files — content is untouched (those files were never deleted; rsync merely
can't update their timestamps). Ignore.

### 5. Authoritative loss/completeness check (the step people skip)

Set-diff the snapshot's directory listing against live, minus KNOWN intentional
removals (quarantine/moves you made yourself). Use `~/.claude/skills/macos-rm-recovery/scripts/snapshot_diff.py`:

```bash
python3 ~/.claude/skills/macos-rm-recovery/scripts/snapshot_diff.py /tmp/snap/Users/<user> ~ --exclude-file known-moves.txt
```

Repeat restore (step 4) for anything it reports, then rerun until it prints an empty
diff. "Empty diff" is the completion criterion — not "it looks complete."

### 6. Clean up

```bash
sudo umount /tmp/snap
```

Have the user fully restart their terminal — restored shell/prompt/toolchain configs
(starship, mise) take effect on next launch.

## Pitfalls

- **NEVER hand the user a raw `rm` command, ever — including for "obviously empty" targets.**
  This incident was caused by a typo'd variant of a "safe" rm one-liner. Cleanup
  instructions must be `mv <target> <quarantine-dir>/`; deletion stays a manual,
  user-initiated act. Prefer read-only sudo commands and say why each is non-destructive.
- The snapshot predates the incident: changes made in the window between snapshot time
  and incident time (24 min in the live case) are unrecoverable from it. State this
  window to the user explicitly.
- Plain `cp -a` / `rsync -a` without no-clobber flags would roll live files back to
  snapshot state — always `--ignore-existing` / `-n`.
- Local snapshots expire (~24h) and are taken roughly hourly — if none predates the
  incident, go to the external Time Machine destination (`tmutil destinationinfo`).
- Don't diagnose from memory or partial inventories; only the snapshot set-diff is
  authoritative (it found 4x more losses than targeted checks in the live incident).

## Verification

- Mount succeeded: `mount | grep /tmp/snap` shows the snapshot; `ls /tmp/snap/Users/<user>` readable.
- Per-directory restore: `ls ~/.config | wc -l` equals `ls $SNAP/.config | wc -l`
  (live incident: 39/39 after restore, from 5 before).
- Completion: `snapshot_diff.py` prints an empty missing-list.
- Functional: after terminal restart, prompt/toolchain versions match pre-incident
  (live tell: python 3.13.2 reverted to mise-pinned 3.11.15).

## Provenance

- **Source:** live incident recovery performed in a Claude Code session, 2026-07-07,
  macOS (Darwin 25.6.0), APFS, Time Machine local snapshots enabled.
- **Learned:** 2026-07-07.
- **Verified:** steps 1–5 executed live with recorded output, including both mount
  failure modes and the benign rsync errors. Step 6 (`umount`) is standard but was
  UNVERIFIED in the source session (snapshot was still mounted at write time).
- **Review by:** next macOS major release, or if `mount_apfs`/TCC semantics change.
