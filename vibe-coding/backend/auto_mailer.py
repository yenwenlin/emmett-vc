import os
import time
import json
from typing import List, Dict, Any, Optional

from email_utils import send_email


def read_csv_records(file_path: str) -> List[Dict[str, Any]]:
    import csv
    records: List[Dict[str, Any]] = []
    with open(file_path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            records.append(row)
    return records


def read_xlsx_records(file_path: str) -> List[Dict[str, Any]]:
    from openpyxl import load_workbook
    wb = load_workbook(file_path)
    ws = wb.active
    header_cells = next(ws.iter_rows(min_row=1, max_row=1))
    headers = [str(cell.value or '').strip() for cell in header_cells]
    records: List[Dict[str, Any]] = []
    for row in ws.iter_rows(min_row=2):
        record: Dict[str, Any] = {}
        for idx, cell in enumerate(row):
            key = headers[idx] if idx < len(headers) else f'col_{idx}'
            record[key] = '' if cell.value is None else str(cell.value)
        records.append(record)
    return records


def load_state(state_file: str) -> Dict[str, Any]:
    if not os.path.exists(state_file):
        return {"last_count": 0, "last_mtime": 0}
    try:
        with open(state_file, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return {"last_count": 0, "last_mtime": 0}


def save_state(state_file: str, state: Dict[str, Any]) -> None:
    tmp = state_file + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(state, f)
    os.replace(tmp, state_file)


def extract_email(record: Dict[str, Any]) -> str:
    candidates = ['email', '電子郵件', 'Email', 'E-mail']
    for key in candidates:
        if key in record and record[key]:
            return str(record[key]).strip()
    return ''


def extract_name(record: Dict[str, Any]) -> str:
    candidates = ['name', '姓名']
    for key in candidates:
        if key in record and record[key]:
            return str(record[key]).strip()
    return ''


def build_email_subject(record: Dict[str, Any]) -> str:
    return "感謝填寫表單，請查收資訊"


def build_email_body(record: Dict[str, Any]) -> str:
    name = extract_name(record) or '您好'
    lines = [
        f"{name}，您好：",
        "\n感謝您填寫我們的 Google 表單。",
        "我們已收到您的資料，請查收此郵件並確認無誤。",
        "若有任何問題，直接回覆此郵件與我們聯繫。",
    ]
    return "\n".join(lines)


def process_file_once(file_path: str, state_file: str, dry_run: bool = False) -> int:
    if not os.path.exists(file_path):
        return 0
    ext = os.path.splitext(file_path)[1].lower()
    if ext == '.csv':
        records = read_csv_records(file_path)
    elif ext in ('.xlsx', '.xlsm'):
        records = read_xlsx_records(file_path)
    else:
        raise ValueError('Unsupported file type. Use .csv or .xlsx')

    state = load_state(state_file)
    last_count = int(state.get('last_count', 0))
    last_mtime = float(state.get('last_mtime', 0))
    current_mtime = os.path.getmtime(file_path)

    # If file modified or grown, process new rows
    new_rows = []
    if current_mtime != last_mtime or len(records) > last_count:
        start_index = last_count if len(records) >= last_count else 0
        new_rows = records[start_index:]

    sent_count = 0
    for record in new_rows:
        email = extract_email(record)
        if not email:
            continue
        subject = build_email_subject(record)
        body = build_email_body(record)
        if dry_run:
            print(f"[DRY-RUN] Would send to {email}: {subject}")
            sent = True
        else:
            sent = send_email([email], subject, body)
        if sent:
            sent_count += 1

    # Update state
    if new_rows:
        save_state(state_file, {"last_count": len(records), "last_mtime": current_mtime})

    return sent_count


def run_watcher(file_path: str, interval_seconds: int = 30, dry_run: bool = False) -> None:
    state_file = file_path + '.state.json'
    print(f"📄 Watching: {file_path}")
    print(f"⏱  Interval: {interval_seconds}s | Dry-run: {dry_run}")
    while True:
        try:
            sent = process_file_once(file_path, state_file, dry_run=dry_run)
            if sent:
                print(f"✉️  Sent {sent} email(s)")
        except Exception as e:
            print(f"⚠️  Error: {e}")
        time.sleep(interval_seconds)


def main():
    import argparse
    parser = argparse.ArgumentParser(description='Watch a Google Form export and auto-send emails via Gmail SMTP')
    parser.add_argument('--file', required=True, help='Path to CSV or XLSX export')
    parser.add_argument('--interval', type=int, default=30, help='Polling interval seconds')
    parser.add_argument('--dry-run', action='store_true', help='Do not actually send emails')
    args = parser.parse_args()

    run_watcher(args.file, interval_seconds=args.interval, dry_run=args.dry_run)


if __name__ == '__main__':
    main()


