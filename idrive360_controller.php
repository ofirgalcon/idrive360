<?php

/**
 * Idrive360_controller class
 *
 * @package munkireport
 */
class Idrive360_controller extends Module_controller
{
    public function __construct()
    {
        $this->module_path = dirname(__FILE__);
    }

    /**
     * Retrieve idrive360 data for a serial number (tab)
     */
    public function get_data($serial_number = '')
    {
        $serial_number = preg_replace("/[^A-Za-z0-9_\-]+/", '', $serial_number);

        jsonView(
            Idrive360_model::selectRaw('installed, idrive360_version, idrive360_release_date, idrivedaemon_version, idrive_logs_size_bytes, multiple_mac_enabled, multiple_mac_folder_name, last_backup_time_raw, last_backup_time_epoch, last_backup_status_raw, last_backup_status_epoch, last_backup_status_code1, last_backup_status_code2, last_backup_success_epoch, last_backup_fail_epoch, backup_fail_count, backup_failure_msg, backup_set_size_total, backup_set_size_entries, backup_set_size_map_json, fda_granted_for_daemon, fda_daemon_restarted, fda_timer_running, script_version, collected_at')
                ->whereSerialNumber($serial_number)
                ->filter()
                ->get()
                ->toArray()
        );
    }

    /**
     * Widget: installed vs not installed
     */
    public function get_installed_stats()
    {
        jsonView(
            Idrive360_model::selectRaw("COUNT(CASE WHEN `installed` = '1' THEN 1 END) AS 'installed'")
                ->selectRaw("COUNT(CASE WHEN `installed` = '0' OR `installed` IS NULL THEN 1 END) AS 'not_installed'")
                ->filter()
                ->first()
                ->toLabelCount()
        );
    }

    /**
     * Widget: Full Disk Access granted for daemon
     */
    public function get_fda_granted_stats()
    {
        jsonView(
            Idrive360_model::selectRaw("COUNT(CASE WHEN `fda_granted_for_daemon` = '1' THEN 1 END) AS 'fda_granted'")
                ->selectRaw("COUNT(CASE WHEN `fda_granted_for_daemon` = '0' THEN 1 END) AS 'fda_not_granted'")
                ->selectRaw("COUNT(CASE WHEN `fda_granted_for_daemon` IS NULL THEN 1 END) AS 'unknown'")
                ->filter()
                ->first()
                ->toLabelCount()
        );
    }

    /**
     * Widget: last backup age buckets
     *
     * - fresh: < 7 days
     * - stale: 7-29 days
     * - very_stale: 30+ days
     */
    public function get_last_backup_age_stats()
    {
        $current_time = time();

        jsonView(
            Idrive360_model::selectRaw(
            "SUM(CASE WHEN COALESCE(`last_backup_success_epoch`, `last_backup_time_epoch`) > 0 AND $current_time - COALESCE(`last_backup_success_epoch`, `last_backup_time_epoch`) < 604800 THEN 1 END) AS fresh"
        )
            ->selectRaw(
                "SUM(CASE WHEN COALESCE(`last_backup_success_epoch`, `last_backup_time_epoch`) > 0 AND $current_time - COALESCE(`last_backup_success_epoch`, `last_backup_time_epoch`) >= 604800 AND $current_time - COALESCE(`last_backup_success_epoch`, `last_backup_time_epoch`) < 2592000 THEN 1 END) AS stale"
            )
            ->selectRaw(
                "SUM(CASE WHEN COALESCE(`last_backup_success_epoch`, `last_backup_time_epoch`) > 0 AND $current_time - COALESCE(`last_backup_success_epoch`, `last_backup_time_epoch`) >= 2592000 THEN 1 END) AS very_stale"
            )
            ->filter()
            ->first()
            ->toLabelCount()
        );
    }

    /**
     * Widget: version distribution (bargraph)
     *
     * Returns array of {label, count}, sorted newest -> oldest
     */
    public function get_version_stats()
    {
        $rows = Idrive360_model::selectRaw('idrive360_version AS label, count(*) AS count')
            ->whereNotNull('idrive360_version')
            ->where('idrive360_version', '!=', '')
            ->filter()
            ->groupBy('idrive360_version')
            ->get()
            ->toArray();

        // Normalize counts and sort by semantic version (desc)
        $out = [];
        foreach ($rows as $row) {
            if (!isset($row['label']) || $row['label'] === null || $row['label'] === '') {
                continue;
            }
            $out[] = [
                'label' => $row['label'],
                'count' => intval($row['count'] ?? 0),
            ];
        }

        usort($out, function ($a, $b) {
            $av = (string)($a['label'] ?? '');
            $bv = (string)($b['label'] ?? '');

            // Put Unknown/empty at the end (defensive)
            if ($av === 'Unknown' && $bv !== 'Unknown') {
                return 1;
            }
            if ($bv === 'Unknown' && $av !== 'Unknown') {
                return -1;
            }

            // version_compare returns: -1 if a<b, 0 if equal, 1 if a>b
            // We want newest first
            $cmp = version_compare($av, $bv);
            if ($cmp === 0) {
                // Tie-breaker: higher count first
                return intval($b['count'] ?? 0) <=> intval($a['count'] ?? 0);
            }
            return $cmp * -1;
        });

        jsonView($out);
    }
}

