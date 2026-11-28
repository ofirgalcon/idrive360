#!/usr/local/munkireport/munkireport-python3

"""
IDrive360 collection script for MunkiReport

Writes idrive360.plist to the module cache directory.

Script versioning:
- If you change this script, bump SCRIPT_VERSION.
"""

import json
import os
import plistlib
import re
import subprocess
import time
import xml.etree.ElementTree as ET
from datetime import datetime, timezone

SCRIPT_VERSION = "2.1"


IDRIVE_BASE_DIR = "/Library/Application Support/IDrive360"
IDRIVE_HELPERTOOLS_DIR = os.path.join(IDRIVE_BASE_DIR, "IDriveHelperTools")
IDRIVE_APP_INFO_PLIST = os.path.join(IDRIVE_HELPERTOOLS_DIR, "IDrive360.app", "Contents", "Info.plist")
IDRIVE_DAEMON_INFO_PLIST = os.path.join(IDRIVE_HELPERTOOLS_DIR, "IDriveDaemon.app", "Contents", "Info.plist")
IDRIVE_SESSIONLOGS_LOGXML_DIR = os.path.join(IDRIVE_BASE_DIR, "SessionLogsNew", "LOGXML")


def _ensure_cache_dir(path: str) -> None:
    if not os.path.exists(path):
        os.makedirs(path, exist_ok=True)


def _read_text(path: str) -> str:
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        return f.read().strip()


def _read_plist(path: str):
    with open(path, "rb") as f:
        return plistlib.load(f)


def _dt_to_epoch_seconds(value) -> int:
    """
    Convert datetime-like values from plistlib into epoch seconds.
    - If timezone-aware, use UTC timestamp.
    - If naive, treat as UTC to avoid locale/timezone ambiguity in storage.
    """
    if value is None:
        return None
    if not isinstance(value, datetime):
        return None

    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return int(value.timestamp())


def _parse_last_backup_time(raw: str):
    """
    Parse file content like: '01-29-2026 08:44:08_1'
    Returns (epoch_seconds, flag_int) or (None, None)
    """
    if not raw:
        return (None, None)

    parts = raw.split("_", 1)
    dt_part = parts[0].strip()
    flag_part = parts[1].strip() if len(parts) == 2 else ""

    epoch = None
    flag = None

    try:
        dt = datetime.strptime(dt_part, "%m-%d-%Y %H:%M:%S")
        # Treat as local time for display parity with the app, then store as epoch seconds
        epoch = int(time.mktime(dt.timetuple()))
    except Exception:
        epoch = None

    try:
        flag = int(flag_part) if flag_part != "" else None
    except Exception:
        flag = None

    return (epoch, flag)


def _parse_last_backup_status(raw: str):
    """
    Parse string like: '1769676248_1_0'
    Returns (epoch_seconds, code1, code2) or (None, None, None)
    """
    if not raw:
        return (None, None, None)

    parts = raw.split("_")
    epoch = None
    code1 = None
    code2 = None

    try:
        epoch = int(parts[0])
    except Exception:
        epoch = None

    if len(parts) > 1:
        try:
            code1 = int(parts[1])
        except Exception:
            code1 = None

    if len(parts) > 2:
        try:
            code2 = int(parts[2])
        except Exception:
            code2 = None

    return (epoch, code1, code2)


def _list_profile_dirs(base_dir: str):
    """
    IDrive360 stores per-profile state under a long random folder name.
    We treat any directory containing '.idDetails.plist' OR 'lastBackupTime' as a profile dir.
    """
    if not os.path.isdir(base_dir):
        return []

    skip_names = {
        "IDriveHelperTools",
        "Logs",
        "SessionLogsNew",
        "UninstallerSupport",
    }

    out = []
    try:
        for entry in os.listdir(base_dir):
            if entry.startswith("."):
                continue
            if entry in skip_names:
                continue
            path = os.path.join(base_dir, entry)
            if not os.path.isdir(path):
                continue

            marker_1 = os.path.join(path, ".idDetails.plist")
            marker_2 = os.path.join(path, "lastBackupTime")
            if os.path.isfile(marker_1) or os.path.isfile(marker_2):
                out.append(path)
    except Exception:
        return []

    out.sort()
    return out


def _safe_int(value):
    try:
        return int(value)
    except Exception:
        return None


def _parse_yesno_bool(value):
    """
    Parse vendor-style YES/NO strings to 1/0.
    """
    if value is None:
        return None
    s = str(value).strip().lower()
    if s in ("yes", "y", "true", "1"):
        return 1
    if s in ("no", "n", "false", "0"):
        return 0
    return None


def _find_profile_with_file(profiles, filename, preferred_profile=None):
    """
    Return the first profile directory that contains filename.
    Prefer preferred_profile if it contains the file.
    """
    if preferred_profile and os.path.isfile(os.path.join(preferred_profile, filename)):
        return preferred_profile
    for p in profiles or []:
        if os.path.isfile(os.path.join(p, filename)):
            return p
    return preferred_profile


def _parse_hms_duration(duration_str: str):
    """
    Parse duration like '00:08:09' into seconds.
    """
    if not duration_str:
        return None
    parts = duration_str.strip().split(":")
    if len(parts) != 3:
        return None
    try:
        h = int(parts[0])
        m = int(parts[1])
        s = int(parts[2])
        return (h * 3600) + (m * 60) + s
    except Exception:
        return None


def _parse_mmddyyyy_hhmmss(dt_str: str):
    """
    Parse date/time like '01-30-2026 02:17:02' as local time, return epoch seconds.
    """
    if not dt_str:
        return None
    try:
        dt = datetime.strptime(dt_str.strip(), "%m-%d-%Y %H:%M:%S")
        return int(time.mktime(dt.timetuple()))
    except Exception:
        return None


def _status_kind(status: str):
    """
    Classify vendor status strings into coarse buckets.

    We accept variants like:
      - "Success", "Success*", "  Success*"
      - "Fail", "Failure", "Error", etc.

    Some builds appear to include leading non-alphanumerics or invisible markers;
    we defensively strip those to avoid false "Never" in the UI.
    """
    s = (status or "")
    # Strip common invisible markers then normalize
    s = s.replace("\ufeff", "").replace("\u200e", "").replace("\u200f", "")
    s = s.strip().lower()
    # Remove leading non-alphanumerics (e.g. bullets/icons)
    s = re.sub(r"^[^a-z0-9]+", "", s)

    if s.startswith(("success", "succeed", "completed", "complete")):
        return "success"
    if s.startswith(("fail", "error")):
        return "fail"
    return None


def _du_dir_size_bytes(path: str) -> int:
    """
    Return the directory size in bytes using du.

    We use `du -sk` for a fast-ish single total in KiB, then convert to bytes.
    """
    if not path or not os.path.isdir(path):
        return None

    try:
        proc = subprocess.run(
            ["/usr/bin/du", "-sk", path],
            check=False,
            capture_output=True,
            text=True,
            timeout=60,
        )
    except Exception:
        return None

    if proc.returncode != 0:
        return None

    out = (proc.stdout or "").strip()
    if not out:
        return None

    # Expected: "<kib>\t/path"
    try:
        kib_str = out.split(None, 1)[0]
        kib = int(kib_str)
        if kib < 0:
            return None
        return kib * 1024
    except Exception:
        return None


def _sessionlogsnew_best_from_logxml(logxml_dir: str, mpc_name: str = None):
    """
    Prefer SessionLogsNew/LOGXML because it matches the iDrive UI "View Logs" list.
    These files are small XML documents with a <records> root.

    If mpc_name is provided, only consider records matching <mpc>.
    Returns dict with best_any / best_success / best_fail records.
    """
    if not logxml_dir or not os.path.isdir(logxml_dir):
        return None

    try:
        entries = os.listdir(logxml_dir)
    except Exception:
        return None

    xml_paths = []
    for name in entries:
        if not name.lower().endswith(".xml"):
            continue
        path = os.path.join(logxml_dir, name)
        if not os.path.isfile(path):
            continue
        try:
            mtime = os.path.getmtime(path)
        except Exception:
            mtime = 0
        xml_paths.append((mtime, path))

    if not xml_paths:
        return None

    # Newest first
    xml_paths.sort(key=lambda t: t[0], reverse=True)

    best_any = None
    best_success = None
    best_fail = None

    for _mtime, path in xml_paths:
        try:
            tree = ET.parse(path)
            root = tree.getroot()
        except Exception:
            continue

        for rec in root.findall("record"):
            dt_str = (rec.findtext("datetime") or "").strip()
            end_epoch = _parse_mmddyyyy_hhmmss(dt_str)
            if not end_epoch:
                continue

            mpc = (rec.findtext("mpc") or "").strip()
            if mpc_name and mpc and mpc.lower() != str(mpc_name).strip().lower():
                continue

            status = (rec.findtext("status") or "").strip()
            optype = (rec.findtext("optype") or "").strip()

            candidate = {
                "end_epoch": end_epoch,
                "end_datetime_str": dt_str,
                "status": status,
                "optype": optype,
                "path": path,
            }

            if best_any is None or end_epoch > int(best_any.get("end_epoch") or 0):
                best_any = candidate

            kind = _status_kind(status)
            if kind == "success":
                if best_success is None or end_epoch > int(best_success.get("end_epoch") or 0):
                    best_success = candidate
            elif kind == "fail":
                if best_fail is None or end_epoch > int(best_fail.get("end_epoch") or 0):
                    best_fail = candidate

        # Early exit: once we've found all three, and files are processed in descending mtime,
        # it's very unlikely older files contain a newer record.
        if best_any and best_success and best_fail:
            break

    if not best_any and not best_success and not best_fail:
        return None

    return {"best_any": best_any, "best_success": best_success, "best_fail": best_fail}


def _sessionupload_best_record_from_xml(xml_text: str, status_prefixes=None):
    """
    SessionUpload XML files appear to be a sequence of <record> elements (no single root).
    We wrap them in a <root> node for parsing.

    Returns dict with:
      - end_epoch
      - end_datetime_str
      - duration_seconds
      - status
      - optype
    """
    if not xml_text:
        return None

    # Wrap to make well-formed XML
    wrapped = "<root>\n%s\n</root>" % xml_text
    try:
        root = ET.fromstring(wrapped)
    except Exception:
        return None

    candidates = []
    for rec in root.findall("record"):
        dt_str = (rec.findtext("datetime") or "").strip()
        end_epoch = _parse_mmddyyyy_hhmmss(dt_str)
        if not end_epoch:
            continue

        status = (rec.findtext("status") or "").strip()
        optype = (rec.findtext("optype") or "").strip()
        dur_str = (rec.findtext("duration") or "").strip()
        dur_seconds = _parse_hms_duration(dur_str)

        candidates.append(
            {
                "end_epoch": end_epoch,
                "end_datetime_str": dt_str,
                "duration_seconds": dur_seconds,
                "status": status,
                "optype": optype,
            }
        )

    if not candidates:
        return None

    # Optional filter by status (prefix match, case-insensitive)
    if status_prefixes:
        prefixes = tuple(str(p).strip().lower() for p in status_prefixes if str(p).strip())
        if prefixes:
            filtered = []
            for r in candidates:
                s = (r.get("status") or "").strip().lower()
                if s.startswith(prefixes):
                    filtered.append(r)
            candidates = filtered

    if not candidates:
        return None

    # Pick the newest record by end time (regardless of status unless filtered above).
    candidates.sort(key=lambda r: r.get("end_epoch") or 0, reverse=True)
    return candidates[0]


def _get_latest_sessionupload_record(profile_dir: str, status_prefixes=None, max_files: int = 10):
    """
    Find the most recent backup session record from SessionUpload XML.
    This is closer to what the iDrive UI "View Logs" shows than lastBackupTime.
    """
    sessionupload_dir = os.path.join(profile_dir, "SessionUpload")
    if not os.path.isdir(sessionupload_dir):
        return None

    xml_files = []
    try:
        for root, _dirs, files in os.walk(sessionupload_dir):
            for name in files:
                if not name.lower().endswith(".xml"):
                    continue
                path = os.path.join(root, name)
                try:
                    mtime = os.path.getmtime(path)
                except Exception:
                    mtime = 0
                xml_files.append((mtime, path))
    except Exception:
        return None

    if not xml_files:
        return None

    # Parse a limited number of newest files for performance
    xml_files.sort(key=lambda t: t[0], reverse=True)
    try:
        max_files = int(max_files)
    except Exception:
        max_files = 10
    if max_files <= 0:
        max_files = 10
    xml_files = xml_files[:max_files]

    best = None
    for _mtime, path in xml_files:
        try:
            with open(path, "r", encoding="utf-8", errors="ignore") as f:
                content = f.read()
        except Exception:
            continue

        rec = _sessionupload_best_record_from_xml(content, status_prefixes=status_prefixes)
        if not rec:
            continue

        if best is None or (rec.get("end_epoch") or 0) > (best.get("end_epoch") or 0):
            best = rec

    return best


def main():
    cachedir = "%s/cache" % os.path.dirname(os.path.realpath(__file__))
    _ensure_cache_dir(cachedir)
    output_plist = os.path.join(cachedir, "idrive360.plist")

    result = {
        "installed": 0,
        "script_version": SCRIPT_VERSION,
        "collected_at": int(time.time()),
    }

    # Basic presence check
    if not os.path.isdir(IDRIVE_BASE_DIR) or not os.path.isdir(IDRIVE_HELPERTOOLS_DIR):
        with open(output_plist, "wb") as fp:
            plistlib.dump(result, fp, fmt=plistlib.FMT_XML)
        return

    # App versions
    if os.path.isfile(IDRIVE_APP_INFO_PLIST):
        try:
            info = _read_plist(IDRIVE_APP_INFO_PLIST)
            if isinstance(info, dict):
                result["idrive360_version"] = info.get("CFBundleShortVersionString")
                result["idrive360_release_date"] = info.get("ReleaseDate")
        except Exception:
            pass

    if os.path.isfile(IDRIVE_DAEMON_INFO_PLIST):
        try:
            info = _read_plist(IDRIVE_DAEMON_INFO_PLIST)
            if isinstance(info, dict):
                result["idrivedaemon_version"] = info.get("CFBundleShortVersionString") or info.get("CFBundleVersion")
        except Exception:
            pass

    # Mark installed if either app is present
    if result.get("idrive360_version") or result.get("idrivedaemon_version"):
        result["installed"] = 1
    else:
        # Still consider installed if base dir exists; some installs might not include these bundles
        result["installed"] = 1

    # Local disk usage of the iDrive360 data directory (includes logs/state)
    logs_size_bytes = _du_dir_size_bytes(IDRIVE_BASE_DIR)
    if logs_size_bytes is not None:
        # Store as string to avoid 32-bit integer overflow in some server-side plist parsers.
        # JS formatters and DB will still treat it as numeric.
        result["idrive_logs_size_bytes"] = str(logs_size_bytes)

    # Choose a profile dir (best/most recent based on SessionUpload and fallbacks)
    profiles = _list_profile_dirs(IDRIVE_BASE_DIR)
    profile_dir = None
    best_profile_record = None
    for pdir in profiles:
        rec = _get_latest_sessionupload_record(pdir)
        if rec and (best_profile_record is None or (rec.get("end_epoch") or 0) > (best_profile_record.get("end_epoch") or 0)):
            best_profile_record = rec
            profile_dir = pdir

    # Fall back to first profile dir if we can't determine best from SessionUpload
    if profile_dir is None and profiles:
        profile_dir = profiles[0]

    # Multiple Mac backup state (global)
    multiple_mac_state_plist = os.path.join(IDRIVE_BASE_DIR, "IDriveMultipleMacState.plist")
    if os.path.isfile(multiple_mac_state_plist):
        try:
            mm = _read_plist(multiple_mac_state_plist)
            # mm is a dict keyed by profile id
            if isinstance(mm, dict):
                mm_entry = None
                if profile_dir:
                    profile_id = os.path.basename(profile_dir)
                    if profile_id in mm and isinstance(mm[profile_id], dict):
                        mm_entry = mm[profile_id]
                if mm_entry is None and len(mm) == 1:
                    only_key = list(mm.keys())[0]
                    if isinstance(mm[only_key], dict):
                        mm_entry = mm[only_key]

                if isinstance(mm_entry, dict):
                    result["multiple_mac_enabled"] = 1 if str(mm_entry.get("EnableMultipleMacBackupKey", "")).strip() == "1" else 0
                    result["multiple_mac_folder_name"] = mm_entry.get("MultipleMacFolderName")
        except Exception:
            pass

    # Prefer SessionLogsNew/LOGXML (matches iDrive UI "View Logs" list).
    # This is global to IDrive360, so we do this even if we fail to detect a profile dir.
    used_sessionlogsnew = False
    mpc_name = result.get("multiple_mac_folder_name") or None
    logxml_best = _sessionlogsnew_best_from_logxml(IDRIVE_SESSIONLOGS_LOGXML_DIR, mpc_name=mpc_name)
    if not logxml_best and mpc_name:
        # If the profile folder name doesn't match <mpc> values, fall back to unfiltered parsing
        logxml_best = _sessionlogsnew_best_from_logxml(IDRIVE_SESSIONLOGS_LOGXML_DIR, mpc_name=None)

    if logxml_best:
        best_any = logxml_best.get("best_any")
        if best_any and best_any.get("end_epoch"):
            result["last_backup_time_epoch"] = int(best_any.get("end_epoch"))
            if best_any.get("end_datetime_str"):
                result["last_backup_time_raw"] = best_any.get("end_datetime_str")
            used_sessionlogsnew = True

            # If the latest record is itself a success/fail, reflect it even if the log schema
            # doesn't provide a clean status for every record set.
            k = _status_kind(best_any.get("status"))
            if k == "success" and result.get("last_backup_success_epoch") is None:
                result["last_backup_success_epoch"] = int(best_any.get("end_epoch"))
            elif k == "fail" and result.get("last_backup_fail_epoch") is None:
                result["last_backup_fail_epoch"] = int(best_any.get("end_epoch"))

        best_success = logxml_best.get("best_success")
        if best_success and best_success.get("end_epoch"):
            result["last_backup_success_epoch"] = int(best_success.get("end_epoch"))

        best_fail = logxml_best.get("best_fail")
        if best_fail and best_fail.get("end_epoch"):
            result["last_backup_fail_epoch"] = int(best_fail.get("end_epoch"))

    # Profile-scoped status files
    if profile_dir:
        # FDA daemon status (permissions signal)
        #
        # Vendor location differs across installs:
        # - Some machines store FDADaemonInfo.plist under the profile dir
        # - Others store it directly under the base dir (/Library/Application Support/IDrive360)
        #
        # Try profile dirs first (any of them), then fall back to base dir.
        fda_profile_dir = _find_profile_with_file(profiles, "FDADaemonInfo.plist", preferred_profile=profile_dir)
        fda_paths = []
        if fda_profile_dir:
            fda_paths.append(os.path.join(fda_profile_dir, "FDADaemonInfo.plist"))
        fda_paths.append(os.path.join(IDRIVE_BASE_DIR, "FDADaemonInfo.plist"))

        for fda_daemon_info_path in fda_paths:
            if not os.path.isfile(fda_daemon_info_path):
                continue
            try:
                fda = _read_plist(fda_daemon_info_path)
                if isinstance(fda, dict):
                    result["fda_granted_for_daemon"] = _parse_yesno_bool(fda.get("isFDAGrantedForDaemon"))
                    result["fda_daemon_restarted"] = _parse_yesno_bool(fda.get("isDaemonRestarted"))
                    result["fda_timer_running"] = _parse_yesno_bool(fda.get("isFDATimerRunning"))
                    break
            except Exception:
                pass

        # Fallback: SessionUpload (contains more granular events than the UI list on some installs)
        if not used_sessionlogsnew:
            session_rec_any = _get_latest_sessionupload_record(profile_dir, max_files=10)
            if session_rec_any and session_rec_any.get("end_epoch"):
                end_epoch = session_rec_any.get("end_epoch")
                result["last_backup_time_epoch"] = int(end_epoch)
                if session_rec_any.get("end_datetime_str"):
                    result["last_backup_time_raw"] = session_rec_any.get("end_datetime_str")
                # If the latest attempt was a success, reflect it for listing/reporting.
                k = _status_kind(session_rec_any.get("status"))
                if k == "success" and result.get("last_backup_success_epoch") is None:
                    result["last_backup_success_epoch"] = int(end_epoch)
                elif k == "fail" and result.get("last_backup_fail_epoch") is None:
                    result["last_backup_fail_epoch"] = int(end_epoch)

            # Keep last success/failure timestamps current from SessionUpload (even if latest attempt failed).
            session_rec_success = _get_latest_sessionupload_record(profile_dir, status_prefixes=("success",), max_files=50)
            if session_rec_success and session_rec_success.get("end_epoch"):
                result["last_backup_success_epoch"] = int(session_rec_success.get("end_epoch"))

            session_rec_fail = _get_latest_sessionupload_record(profile_dir, status_prefixes=("fail", "error"), max_files=50)
            if session_rec_fail and session_rec_fail.get("end_epoch"):
                result["last_backup_fail_epoch"] = int(session_rec_fail.get("end_epoch"))
        else:
            # If LOGXML gave us "latest" but didn't yield success/fail buckets, try SessionUpload
            # to populate the fields used by listings/widgets.
            if result.get("last_backup_success_epoch") is None:
                session_rec_success = _get_latest_sessionupload_record(profile_dir, status_prefixes=("success",), max_files=50)
                if session_rec_success and session_rec_success.get("end_epoch"):
                    result["last_backup_success_epoch"] = int(session_rec_success.get("end_epoch"))

            if result.get("last_backup_fail_epoch") is None:
                session_rec_fail = _get_latest_sessionupload_record(profile_dir, status_prefixes=("fail", "error"), max_files=50)
                if session_rec_fail and session_rec_fail.get("end_epoch"):
                    result["last_backup_fail_epoch"] = int(session_rec_fail.get("end_epoch"))

        last_backup_time_path = os.path.join(profile_dir, "lastBackupTime")
        if os.path.isfile(last_backup_time_path):
            try:
                raw = _read_text(last_backup_time_path)
                # Only use lastBackupTime to override if we did not use SessionLogsNew/LOGXML.
                epoch, flag = _parse_last_backup_time(raw)
                current_best = result.get("last_backup_time_epoch")
                if (not used_sessionlogsnew) and epoch is not None and (current_best is None or epoch > int(current_best)):
                    result["last_backup_time_raw"] = raw
                    result["last_backup_time_epoch"] = epoch
                if flag is not None:
                    result["last_backup_time_flag"] = flag
            except Exception:
                pass

        last_operation_status_path = os.path.join(profile_dir, "lastOperationStatus.plist")
        if os.path.isfile(last_operation_status_path):
            try:
                los = _read_plist(last_operation_status_path)
                if isinstance(los, dict):
                    raw = los.get("LastBackupStatus")
                    if raw:
                        result["last_backup_status_raw"] = raw
                        epoch, code1, code2 = _parse_last_backup_status(raw)
                        if epoch is not None:
                            result["last_backup_status_epoch"] = epoch
                        if code1 is not None:
                            result["last_backup_status_code1"] = code1
                        if code2 is not None:
                            result["last_backup_status_code2"] = code2
            except Exception:
                pass

        backup_fail_count_path = os.path.join(profile_dir, "BackupFailCount.plist")
        if os.path.isfile(backup_fail_count_path):
            try:
                bfc = _read_plist(backup_fail_count_path)
                if isinstance(bfc, dict):
                    # Note: key appears to be misspelled by vendor as "BackuoFailCount"
                    fail_count = bfc.get("BackuoFailCount")
                    if fail_count is not None:
                        fail_count_int = _safe_int(fail_count)
                        if fail_count_int is not None:
                            result["backup_fail_count"] = fail_count_int

                    result["backup_failure_msg"] = bfc.get("BackupFailureMsg") or ""

                    fail_time = _dt_to_epoch_seconds(bfc.get("BackupFailTime"))
                    success_time = _dt_to_epoch_seconds(bfc.get("BackupSuccessTime"))
                    # SessionUpload matches iDrive "View Logs" most closely.
                    # Only use BackupFailCount timestamps as a fallback if we don't already have values.
                    if fail_time is not None and result.get("last_backup_fail_epoch") is None:
                        result["last_backup_fail_epoch"] = fail_time
                    if success_time is not None and result.get("last_backup_success_epoch") is None:
                        result["last_backup_success_epoch"] = success_time
            except Exception:
                pass

        backup_set_size_path = os.path.join(profile_dir, "backupSetSizeFile.plist")
        if os.path.isfile(backup_set_size_path):
            try:
                bss = _read_plist(backup_set_size_path)
                if isinstance(bss, dict):
                    size_map = {}
                    total = 0
                    for k, v in bss.items():
                        # Values come in as strings (e.g. "3339307")
                        iv = _safe_int(v)
                        if iv is None:
                            continue
                        size_map[str(k)] = iv
                        total += iv

                    result["backup_set_size_entries"] = len(size_map)
                    result["backup_set_size_total"] = total
                    result["backup_set_size_map_json"] = json.dumps(size_map)
            except Exception:
                pass

    # Write results
    with open(output_plist, "wb") as fp:
        plistlib.dump(result, fp, fmt=plistlib.FMT_XML)


if __name__ == "__main__":
    main()

