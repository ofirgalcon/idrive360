<?php
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Capsule\Manager as Capsule;

class Idrive360Init extends Migration
{
    public function up()
    {
        $capsule = new Capsule();
        $capsule::schema()->create('idrive360', function (Blueprint $table) {
            $table->increments('id');
            $table->string('serial_number')->unique();

            $table->boolean('installed')->nullable();
            $table->string('idrive360_version')->nullable();
            $table->string('idrive360_release_date')->nullable();
            $table->string('idrivedaemon_version')->nullable();

            $table->boolean('multiple_mac_enabled')->nullable();
            $table->string('multiple_mac_folder_name')->nullable();

            $table->string('last_backup_time_raw')->nullable();
            $table->bigInteger('last_backup_time_epoch')->nullable();
            $table->integer('last_backup_time_flag')->nullable();

            $table->string('last_backup_status_raw')->nullable();
            $table->bigInteger('last_backup_status_epoch')->nullable();
            $table->integer('last_backup_status_code1')->nullable();
            $table->integer('last_backup_status_code2')->nullable();

            $table->bigInteger('last_backup_success_epoch')->nullable();
            $table->bigInteger('last_backup_fail_epoch')->nullable();
            $table->integer('backup_fail_count')->nullable();
            $table->text('backup_failure_msg')->nullable();

            $table->bigInteger('backup_set_size_total')->nullable();
            $table->integer('backup_set_size_entries')->nullable();
            $table->text('backup_set_size_map_json')->nullable();

            $table->string('script_version')->nullable();
            $table->bigInteger('collected_at')->nullable();

            $table->index('serial_number');
            $table->index('installed');
            $table->index('idrive360_version');
            $table->index('last_backup_time_epoch');
            $table->index('backup_fail_count');
            $table->index('collected_at');
        });
    }

    public function down()
    {
        $capsule = new Capsule();
        $capsule::schema()->dropIfExists('idrive360');
    }
}

