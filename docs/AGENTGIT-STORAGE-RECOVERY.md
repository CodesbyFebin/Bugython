> Historical PR4 design/review record. Not evidence of current RC34 support or release qualification. See RC34-RECONCILIATION.md for current boundaries.

# AgentGit persistent volume recovery

AgentGit's bare repositories live under `BUGYTHON_GIT_ROOT`. Docker Compose now sets this to `/data/agentgit`, inside the named `data` volume that also contains the Bugython SQLite database and signing-key material.

## Required backup order

Git object storage and the relational repository index must be captured as one recovery point. Quiesce application writes first:

1. `docker compose stop app`
2. Back up the Bugython database and keyring using the existing encrypted backup workflow.
3. Back up the AgentGit volume: `python3 scripts/git_storage_backup.py backup --root /data/agentgit --out /backup/agentgit.tar.gz`
4. Verify the Git archive: `python3 scripts/git_storage_backup.py verify --archive /backup/agentgit.tar.gz`
5. Record the archive SHA-256 alongside the database backup manifest.
6. Restart the service: `docker compose start app`

The Git archive includes a deterministic file inventory, SHA-256 for every file, each bare repository's refs, and a successful `git fsck --full` check. Symlinks and non-regular files are rejected.

## Restore

Restore the encrypted database/keyring to the same configured data-volume layout, then restore Git storage to the exact `BUGYTHON_GIT_ROOT` path:

```sh
python3 scripts/git_storage_backup.py verify --archive /backup/agentgit.tar.gz
python3 scripts/git_storage_backup.py restore --archive /backup/agentgit.tar.gz --root /data/agentgit
```

Restore refuses to overwrite a non-empty Git root. After restoring, start Bugython and verify repository visibility, branch refs, file reads, and the repository audit chain. The API recovery test creates a real bare repository, commits a feature branch, archives and removes the volume, restores it, and verifies the original refs and Git objects. The PostgreSQL backup/restore scenario now also backs up a tenant database and matching Git volume, restores the database into a new PostgreSQL database and the Git volume to the same absolute path, then verifies the repository membership, branch, file, commit and event chain.

## Important boundary

The existing `backup.py` SQLite/PostgreSQL backup functions protect the database and signing keyring; they do not by themselves back up bare Git object storage. The separate Git archive is therefore mandatory. Capture both artifacts while writes are stopped, and retain their matching timestamps and SHA-256 values. A backup is not a disaster-recovery qualification until the exact pair has been restored into an isolated environment.
