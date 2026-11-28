<?php

/** @var \Illuminate\Database\Eloquent\Factory $factory */
$factory->define(Idrive360_model::class, function (Faker\Generator $faker) {
    $installed = $faker->boolean(70);
    $lastOk = (int) $faker->dateTimeBetween('-7 days')->format('U');
    $failCount = $faker->numberBetween(0, 3);
    $setEntries = $faker->numberBetween(50, 5000);
    $setTotal = $faker->numberBetween(1_000_000_000, 200_000_000_000);

    return [
        'installed' => $installed ? 'True' : 'False',
        'idrive360_version' => $installed ? $faker->randomElement(['7.0.0.28', '7.1.0.12', '6.9.0.40']) : '',
        'idrive360_release_date' => $installed ? $faker->date('Y-m-d', '-30 days') : '',
        'idrivedaemon_version' => $installed ? $faker->randomElement(['2.0.0.18', '2.1.0.5']) : '',
        'idrive_logs_size_bytes' => $installed ? $faker->numberBetween(100_000, 50_000_000) : 0,
        'multiple_mac_enabled' => $faker->boolean(20) ? 'True' : 'False',
        'multiple_mac_folder_name' => $faker->boolean(20) ? 'demo-mac' : '',
        'last_backup_time_raw' => $installed ? (string) $lastOk : '',
        'last_backup_time_epoch' => $installed ? $lastOk : 0,
        'last_backup_time_flag' => $installed ? $lastOk : 0,
        'last_backup_status_raw' => $installed ? ($failCount ? 'Failed' : 'Success') : '',
        'last_backup_status_epoch' => $installed ? $lastOk : 0,
        'last_backup_status_code1' => $installed ? ($failCount ? '1' : '0') : '',
        'last_backup_status_code2' => $installed ? ($failCount ? 'ERROR' : 'OK') : '',
        'last_backup_success_epoch' => $installed ? $lastOk : 0,
        'last_backup_fail_epoch' => $installed && $failCount ? (int) $faker->dateTimeBetween('-30 days', '-8 days')->format('U') : 0,
        'backup_fail_count' => $installed ? $failCount : 0,
        'backup_failure_msg' => $failCount ? 'Network unreachable' : '',
        'backup_set_size_total' => $installed ? $setTotal : 0,
        'backup_set_size_entries' => $installed ? $setEntries : 0,
        'backup_set_size_map_json' => $installed
            ? json_encode(['Documents' => 500000000, 'Desktop' => 200000000, 'Pictures' => 2000000000])
            : json_encode([]),
        'fda_granted_for_daemon' => $installed ? ($faker->boolean(80) ? 'True' : 'False') : 'False',
        'fda_daemon_restarted' => 'False',
        'fda_timer_running' => 'False',
        'script_version' => '3',
        'collected_at' => (string) time(),
    ];
});
