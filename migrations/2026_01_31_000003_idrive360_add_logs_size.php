<?php
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Capsule\Manager as Capsule;

class Idrive360AddLogsSize extends Migration
{
    public function up()
    {
        $capsule = new Capsule();
        $capsule::schema()->table('idrive360', function (Blueprint $table) {
            $table->bigInteger('idrive_logs_size_bytes')->nullable();
            $table->index('idrive_logs_size_bytes');
        });
    }

    public function down()
    {
        $capsule = new Capsule();
        $capsule::schema()->table('idrive360', function (Blueprint $table) {
            $table->dropIndex(['idrive_logs_size_bytes']);
            $table->dropColumn('idrive_logs_size_bytes');
        });
    }
}

