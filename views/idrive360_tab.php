<div id="lister" style="font-size: large; float: right;">
    <a href="/show/listing/idrive360/idrive360" title="List">
        <i class="btn btn-default tab-btn fa fa-list-alt"></i>
    </a>
</div>
<div id="report_btn" style="font-size: large; float: right;">
    <a href="/show/report/idrive360/idrive360" title="Report">
        <i class="btn btn-default tab-btn fa fa-bar-chart-o"></i>
    </a>
</div>

<h2><i class="fa fa-box-archive"></i> <span data-i18n="idrive360.title"></span></h2>
<div id="idrive360-tab"></div>
<style>
    #idrive360-tab .table {
        table-layout: fixed;
        width: 100%;
    }
    #idrive360-tab col.idrive360-label-col {
        width: 240px;
    }
    #idrive360-tab table > tbody > tr > th {
        overflow-wrap: break-word;
    }
    #idrive360-tab table > tbody > tr > td {
        overflow-wrap: anywhere;
        word-break: break-word;
    }
</style>

<div id="idrive360-msg" data-i18n="listing.loading" class="col-lg-12 text-center"></div>

<script>
$(document).on('appReady', function(){
    var esc = function(s) {
        return $('<div>').text(s == null ? '' : String(s)).html();
    };
    var $idriveCnt = $('#idrive360-cnt');

    var setIdriveBadge = function(text, badgeClass) {
        $idriveCnt
            .removeClass('alert-success alert-warning alert-danger alert-info')
            .removeAttr('data-mr-badge-pending')
            .attr('data-mr-badge-from-tab', '1');
        if (!text) {
            $idriveCnt.empty().hide();
            return;
        }
        $idriveCnt
            .text(text)
            .addClass(badgeClass || 'alert-info')
            .css('display', '');
    };

    $.getJSON(appUrl + '/module/idrive360/get_data/' + serialNumber, function(data){
        if (!data || data.length === 0) {
            $('#idrive360-msg').text(i18n.t('no_data'));
            setIdriveBadge('', '');
            return;
        }

        var d = data[0];
        if (d.installed === null || d.installed === undefined) {
            $('#idrive360-msg').text(i18n.t('no_data'));
            setIdriveBadge('', '');
            return;
        }

        $('#idrive360-msg').text('');

        var rows = '';
        var nowTs = Math.floor(Date.now() / 1000);
        var isInstalledForBadge = (d.installed == 1);
        var failCountForBadge = parseInt(d.backup_fail_count, 10);
        if (isNaN(failCountForBadge) || failCountForBadge < 0) {
            failCountForBadge = 0;
        }
        var successTsForBadge = parseInt(d.last_backup_success_epoch, 10);
        var badgeText = '';
        var badgeClass = '';

        if (!isInstalledForBadge) {
            badgeText = i18n.t('no');
            badgeClass = 'alert-warning';
        } else if (failCountForBadge > 0) {
            badgeText = 'Fail';
            badgeClass = 'alert-danger';
        } else if (!successTsForBadge || isNaN(successTsForBadge) || successTsForBadge <= 0) {
            badgeText = 'Warn';
            badgeClass = 'alert-warning';
        } else {
            var successAge = nowTs - successTsForBadge;
            if (successAge < 0 || successAge < 604800) {
                badgeText = 'OK';
                badgeClass = 'alert-success';
            } else if (successAge < 2592000) {
                badgeText = 'Warn';
                badgeClass = 'alert-warning';
            } else {
                badgeText = 'Old';
                badgeClass = 'alert-danger';
            }
        }

        if (isInstalledForBadge && d.fda_granted_for_daemon == 0 && badgeClass === 'alert-success') {
            badgeText = 'FDA';
            badgeClass = 'alert-warning';
        }
        setIdriveBadge(badgeText, badgeClass);

        var fields = [
            'installed',
            'idrive360_version',
            'idrive360_release_date',
            'idrivedaemon_version',
            'idrive_logs_size_bytes',
            'multiple_mac_enabled',
            'multiple_mac_folder_name',
            'last_backup_time_epoch',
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
            'collected_at'
        ];

        fields.forEach(function(prop){
            // For some fields we want a friendly "not yet" display instead of omitting the row.
            var isInstalled = (d.installed == 1);
            var showEvenIfEmpty = (
                prop === 'last_backup_success_epoch' ||
                prop === 'last_backup_fail_epoch' ||
                prop === 'backup_fail_count'
            );

            if (d[prop] === null || d[prop] === '' || d[prop] === undefined) {
                if (!isInstalled || !showEvenIfEmpty) {
                    return;
                }
            }

            // Format timestamps
            if (prop.endsWith('_epoch') || prop === 'collected_at') {
                var ts = parseInt(d[prop], 10);
                if(!ts || isNaN(ts) || ts <= 0){
                    if (isInstalled && prop === 'last_backup_success_epoch') {
                        rows += '<tr><th>' + i18n.t('idrive360.' + prop) + '</th><td><span class="text-muted">' + i18n.t('idrive360.no_successful_backups_yet') + '</span></td></tr>';
                    } else if (isInstalled && prop === 'last_backup_fail_epoch') {
                        rows += '<tr><th>' + i18n.t('idrive360.' + prop) + '</th><td><span class="text-muted">' + i18n.t('idrive360.no_failures_recorded') + '</span></td></tr>';
                    }
                    return;
                }

                var date = new Date(ts * 1000);
                var title = moment(date).format('llll');
                var fromNow = moment(date).fromNow();

                // Add age classes for backup times
                if (prop === 'last_backup_time_epoch' || prop === 'last_backup_success_epoch') {
                    var age = nowTs - ts;
                    var cls = 'label-info';
                    if (age < 0) {
                        cls = 'label-info';
                    } else if (age < 604800) {
                        cls = 'label-success';
                    } else if (age < 2592000) {
                        cls = 'label-warning';
                    } else {
                        cls = 'label-danger';
                    }
                    rows += '<tr><th>' + i18n.t('idrive360.' + prop) + '</th><td><span class="label ' + cls + '" title="' + title + '">' + fromNow + '</span></td></tr>';
                    return;
                }

                rows += '<tr><th>' + i18n.t('idrive360.' + prop) + '</th><td><span title="' + title + '">' + fromNow + '</span></td></tr>';
                return;
            }

            // Format booleans
            if (prop === 'installed') {
                var installedYes = (d[prop] == 1);
                var installedClass = installedYes ? 'label-success' : 'label-danger';
                rows += '<tr><th>' + i18n.t('idrive360.' + prop) + '</th><td><span class="label ' + installedClass + '">' + (installedYes ? i18n.t('yes') : i18n.t('no')) + '</span></td></tr>';
                return;
            }

            // FDA/daemon booleans
            if (prop === 'fda_granted_for_daemon') {
                var ok = (d[prop] == 1);
                var cls = ok ? 'label-success' : 'label-danger';
                rows += '<tr><th>' + i18n.t('idrive360.' + prop) + '</th><td><span class="label ' + cls + '">' + (ok ? i18n.t('yes') : i18n.t('no')) + '</span></td></tr>';
                return;
            }

            if (prop === 'fda_daemon_restarted' || prop === 'fda_timer_running') {
                var v = (d[prop] == 1);
                var cls2 = v ? 'label-info' : 'label-default';
                rows += '<tr><th>' + i18n.t('idrive360.' + prop) + '</th><td><span class="label ' + cls2 + '">' + (v ? i18n.t('yes') : i18n.t('no')) + '</span></td></tr>';
                return;
            }

            if (prop === 'multiple_mac_enabled') {
                rows += '<tr><th>' + i18n.t('idrive360.' + prop) + '</th><td>' + (d[prop] == 1 ? i18n.t('yes') : i18n.t('no')) + '</td></tr>';
                return;
            }

            if (prop === 'backup_fail_count') {
                var cnt = parseInt(d[prop], 10);
                if (!cnt || isNaN(cnt) || cnt < 0) {
                    cnt = 0;
                }
                var cls = (cnt === 0) ? 'label-success' : 'label-danger';
                rows += '<tr><th>' + i18n.t('idrive360.' + prop) + '</th><td><span class="label ' + cls + '">' + cnt + '</span></td></tr>';
                return;
            }

            if (prop === 'backup_set_size_total') {
                var n = parseInt(d[prop], 10);
                if (!n || isNaN(n) || n < 0) {
                    return;
                }

                var formatted = null;
                try {
                    formatted = n.toLocaleString('en-US');
                } catch (e) {
                    formatted = ('' + n).replace(/\B(?=(\d{3})+(?!\d))/g, ',');
                }

                rows += '<tr><th>' + i18n.t('idrive360.' + prop) + '</th><td><span title="' + n + '">' + formatted + '</span></td></tr>';
                return;
            }

            if (prop === 'idrive_logs_size_bytes') {
                var b = parseInt(d[prop], 10);
                if (isNaN(b) || b < 0) {
                    return;
                }
                var formattedSize = fileSize(b, 2);
                var bytesTitle = null;
                try {
                    bytesTitle = b.toLocaleString('en-US') + ' B';
                } catch (e) {
                    bytesTitle = '' + b + ' B';
                }
                rows += '<tr><th>' + i18n.t('idrive360.' + prop) + '</th><td><span title="' + bytesTitle + '">' + formattedSize + '</span></td></tr>';
                return;
            }

            // Pretty print backup set paths from JSON map
            if (prop === 'backup_set_size_map_json') {
                try {
                    var map = JSON.parse(d[prop]);
                    var keys = Object.keys(map || {}).sort();
                    if (keys.length === 0) {
                        return;
                    }
                    var html = '<ul style="margin:0; padding-left: 18px;">' + keys.map(function(k){
                        return '<li><code>' + esc(k) + '</code></li>';
                    }).join('') + '</ul>';
                    rows += '<tr><th>' + i18n.t('idrive360.' + prop) + '</th><td>' + html + '</td></tr>';
                } catch (e) {
                    // If it's not valid JSON, fall back to escaped text
                    rows += '<tr><th>' + i18n.t('idrive360.' + prop) + '</th><td>' + esc(d[prop]) + '</td></tr>';
                }
                return;
            }

            rows += '<tr><th>' + i18n.t('idrive360.' + prop) + '</th><td>' + esc(d[prop]) + '</td></tr>';
        });

        $('#idrive360-tab')
            .append($('<div style="max-width:700px;">')
                .append($('<table>')
                    .addClass('table table-striped table-condensed')
                    .append($('<colgroup>')
                        .append('<col class="idrive360-label-col">')
                        .append('<col>'))
                    .append($('<tbody>')
                        .append(rows))));
    }).fail(function() {
        $('#idrive360-msg').text(i18n.t('error.loading'));
        // Fail ≠ not installed: show ? without from-tab so prefetch can recover.
        $idriveCnt
            .text('?')
            .removeClass('alert-success alert-warning alert-danger alert-info')
            .addClass('alert-warning')
            .removeAttr('data-mr-badge-pending data-mr-badge-from-tab')
            .css('display', '');
    });
});
</script>

