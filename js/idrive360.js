// IDrive360 listing formatters + filters

// Age buckets:
// - fresh: < 7 days
// - stale: 7-29 days
// - very_stale: 30+ days

var idrive360GetAgeClass = function(epochSeconds){
    var ts = parseInt(epochSeconds, 10);
    if(!ts || isNaN(ts) || ts <= 0){
        return null;
    }
    var now = Math.floor(Date.now() / 1000);
    var age = now - ts;

    // If clock skew (timestamp in future), treat as fresh
    if(age < 0){
        return 'label-info';
    }
    if(age < 604800){
        return 'label-success';
    }
    if(age < 2592000){
        return 'label-warning';
    }
    return 'label-danger';
};

var formatIDrive360LastBackupAge = function(col, row){
    var cell = $('td:eq('+col+')', row);
    var ts = parseInt(cell.text(), 10);
    if(!ts || isNaN(ts) || ts <= 0){
        // If there is no successful backup yet, show a helpful label instead of blank
        var neverText = (typeof i18n !== 'undefined') ? i18n.t('idrive360.never') : 'Never';
        cell.html('<span class="label label-default">'+neverText+'</span>');
        return;
    }

    var labelClass = idrive360GetAgeClass(ts);
    var date = new Date(ts * 1000);
    var title = moment(date).format('llll');
    var text = moment(date).fromNow();

    if(!labelClass){
        cell.html('<span title="'+title+'">'+text+'</span>');
        return;
    }

    cell.html('<span class="label '+labelClass+'" title="'+title+'">'+text+'</span>');
};

var formatIDrive360LogsSize = function(colNumber, row){
    var col = $('td:eq('+colNumber+')', row),
        val = parseInt(col.text(), 10);

    if (isNaN(val) || val < 0) {
        col.text('');
        return;
    }

    col.addClass('text-right').text(fileSize(val, 2));
};

// Filters (hash-driven)

var idrive360InstalledFilter = function(colNumber, d){
    if(d.search.value.match(/^idrive360_installed$/)){
        d.columns[colNumber].search.value = '= 1';
        d.search.value = '';
    }
    if(d.search.value.match(/^idrive360_not_installed$/)){
        d.columns[colNumber].search.value = '= 0';
        d.search.value = '';
    }
};

var idrive360FdaGrantedFilter = function(colNumber, d){
    if(d.search.value.match(/^idrive360_fda_granted$/)){
        d.columns[colNumber].search.value = '= 1';
        d.search.value = '';
    }
    if(d.search.value.match(/^idrive360_fda_not_granted$/)){
        d.columns[colNumber].search.value = '= 0';
        d.search.value = '';
    }
    if(d.search.value.match(/^idrive360_fda_unknown$/)){
        d.columns[colNumber].search.value = 'NULL';
        d.search.value = '';
    }
};

var idrive360LastBackupAgeFilter = function(colNumber, d){
    var currentTime = Math.floor(Date.now() / 1000);

    if(d.search.value.match(/^idrive360_lastbackup_fresh$/)){
        var thresh = (currentTime - 604800);
        d.columns[colNumber].search.value = '> ' + parseInt(thresh);
        d.search.value = '';
    }

    if(d.search.value.match(/^idrive360_lastbackup_stale$/)){
        var newest = (currentTime - 604801);
        var oldest = (currentTime - 2592000);
        d.columns[colNumber].search.value = 'BETWEEN ' + parseInt(oldest) + ' AND ' + parseInt(newest);
        d.search.value = '';
    }

    if(d.search.value.match(/^idrive360_lastbackup_very_stale$/)){
        var threshOld = (currentTime - 2592001);
        d.columns[colNumber].search.value = '< ' + parseInt(threshOld);
        d.search.value = '';
    }
};

