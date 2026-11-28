# MunkiReport IDrive360 Module

Collects **local** status information for IDrive360 Backup on macOS clients and reports it in MunkiReport.

## What this module reads on macOS (client-side)

Primary sources (if present):

- `/Library/Application Support/IDrive360/IDriveHelperTools/IDrive360.app/Contents/Info.plist` (version, release date)
- `/Library/Application Support/IDrive360/IDriveHelperTools/IDriveDaemon.app/Contents/Info.plist` (version)
- `/Library/Application Support/IDrive360` (disk usage for "IDrive Logs Size", via `du -sk`)
- `/Library/Application Support/IDrive360/<profile>/lastBackupTime` (last backup time string)
- `/Library/Application Support/IDrive360/<profile>/lastOperationStatus.plist` (last backup status string)
- `/Library/Application Support/IDrive360/<profile>/BackupFailCount.plist` (success/failure timestamps, fail count)
- `/Library/Application Support/IDrive360/<profile>/backupSetSizeFile.plist` (backup set size map)
- `/Library/Application Support/IDrive360/IDriveMultipleMacState.plist` (multi-Mac settings)

Notes:

- This module intentionally **does not** collect iDrive usernames or passwords. In particular, the scheduler settings file contains a `password` field; we **do not parse** that file.

## Table Schema (`idrive360`)

- `installed` - BOOLEAN
- `idrive360_version` - VARCHAR
- `idrive360_release_date` - VARCHAR
- `idrivedaemon_version` - VARCHAR
- `idrive_logs_size_bytes` - BIGINT (bytes; disk usage of `/Library/Application Support/IDrive360`)
- `multiple_mac_enabled` - BOOLEAN
- `multiple_mac_folder_name` - VARCHAR
- `last_backup_time_raw` - VARCHAR
- `last_backup_time_epoch` - BIGINT (seconds)
- `last_backup_time_flag` - INTEGER
- `last_backup_status_raw` - VARCHAR
- `last_backup_status_epoch` - BIGINT (seconds)
- `last_backup_status_code1` - INTEGER
- `last_backup_status_code2` - INTEGER
- `last_backup_success_epoch` - BIGINT (seconds)
- `last_backup_fail_epoch` - BIGINT (seconds)
- `backup_fail_count` - INTEGER
- `backup_failure_msg` - TEXT
- `backup_set_size_total` - BIGINT (raw units, as reported by IDrive360)
- `backup_set_size_entries` - INTEGER
- `backup_set_size_map_json` - TEXT (JSON map of path -> size)
- `fda_granted_for_daemon` - BOOLEAN (Full Disk Access granted for daemon)
- `fda_daemon_restarted` - BOOLEAN
- `fda_timer_running` - BOOLEAN
- `script_version` - VARCHAR
- `collected_at` - BIGINT (seconds)
