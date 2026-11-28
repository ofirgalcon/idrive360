<?php
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Capsule\Manager as Capsule;

class Idrive360AddFdaDaemonFlags extends Migration
{
    public function up()
    {
        $capsule = new Capsule();
        $capsule::schema()->table('idrive360', function (Blueprint $table) {
            $table->boolean('fda_granted_for_daemon')->nullable();
            $table->boolean('fda_daemon_restarted')->nullable();
            $table->boolean('fda_timer_running')->nullable();

            $table->index('fda_granted_for_daemon');
        });
    }

    public function down()
    {
        $capsule = new Capsule();
        $capsule::schema()->table('idrive360', function (Blueprint $table) {
            $table->dropIndex(['fda_granted_for_daemon']);

            $table->dropColumn('fda_granted_for_daemon');
            $table->dropColumn('fda_daemon_restarted');
            $table->dropColumn('fda_timer_running');
        });
    }
}

