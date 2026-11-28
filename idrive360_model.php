<?php

use munkireport\models\MRModel as Eloquent;

class Idrive360_model extends Eloquent
{
    protected $table = 'idrive360';

    protected $hidden = ['id', 'serial_number'];

    protected $fillable = [
        'serial_number',
        'installed',
        'idrive360_version',
        'idrive360_release_date',
        'idrivedaemon_version',
        'idrive_logs_size_bytes',
        'multiple_mac_enabled',
        'multiple_mac_folder_name',
        'last_backup_time_raw',
        'last_backup_time_epoch',
        'last_backup_time_flag',
        'last_backup_status_raw',
        'last_backup_status_epoch',
        'last_backup_status_code1',
        'last_backup_status_code2',
        'last_backup_success_epoch',
        'last_backup_fail_epoch',
        'backup_fail_count',
        'backup_failure_msg',
        'backup_set_size_total',
        'backup_set_size_entries',
        'backup_set_size_map_json',
        'fda_granted_for_daemon',
        'fda_daemon_restarted',
        'fda_timer_running',
        'script_version',
        'collected_at',
    ];

    public $timestamps = false;
}

