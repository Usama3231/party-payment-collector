from __future__ import annotations

import csv
import os
import re
from datetime import date, datetime
from pathlib import Path
from threading import Lock

FIELDS = [
    "S.No",
    "Name",
    "Semester",
    "Roll Number",
    "Cash",
    "Easypaisa",
    "Total Amount",
    "Payment Method",
    "Date Paid",
    "Status",
    "Notes",
]

IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp"}
_WRITE_LOCK = Lock()


class StorageError(Exception):
    pass


def csv_path() -> Path:
    override = os.environ.get("PARTY_CSV_PATH")
    if override:
        return Path(override)
    return Path.home() / "Desktop" / "Party Payments - 3rd Semester.csv"


def screenshot_dir() -> Path:
    override = os.environ.get("PARTY_SCREENSHOT_DIR")
    if override:
        return Path(override)
    return Path.home() / "Desktop" / "Party Payments" / "Screenshots"


def _read_rows(path: Path) -> tuple[list[dict[str, str]], list[str]]:
    try:
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            return [dict(row) for row in reader], list(reader.fieldnames or [])
    except UnicodeDecodeError:
        with path.open("r", encoding="cp1252", newline="") as handle:
            reader = csv.DictReader(handle)
            return [dict(row) for row in reader], list(reader.fieldnames or [])


def _ensure_storage() -> None:
    try:
        screenshot_dir().mkdir(parents=True, exist_ok=True)
        path = csv_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.exists():
            with path.open("w", encoding="utf-8-sig", newline="") as handle:
                csv.DictWriter(handle, fieldnames=FIELDS).writeheader()
            return
        rows, fields = _read_rows(path)
        if fields != FIELDS:
            with path.open("w", encoding="utf-8-sig", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=FIELDS, extrasaction="ignore")
                writer.writeheader()
                for row in rows:
                    for field in FIELDS:
                        row.setdefault(field, "")
                    writer.writerow(row)
    except PermissionError as exc:
        raise StorageError(
            f"Cannot write to {csv_path()}. Close the file in Excel, then try again."
        ) from exc


def ensure_storage() -> None:
    with _WRITE_LOCK:
        _ensure_storage()


def _safe_part(value: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9]+", "_", value.strip()).strip("_")
    return cleaned[:40] or "student"


def _next_number(rows: list[dict[str, str]]) -> int:
    numbers: list[int] = []
    for row in rows:
        value = (row.get("S.No") or "").strip()
        if value.isdigit():
            numbers.append(int(value))
    return max(numbers, default=0) + 1


def _append_submission(
    *,
    name: str,
    semester: str,
    roll_number: str,
    amount: float,
    method: str,
    screenshot_name: str | None = None,
    screenshot_bytes: bytes | None = None,
) -> tuple[dict[str, str], Path | None]:
    name = name.strip()
    roll_number = roll_number.strip()
    if not name:
        raise ValueError("Enter your full name.")
    if not roll_number:
        raise ValueError("Enter your roll number.")
    if not semester:
        raise ValueError("Select your semester.")
    if amount is None or amount <= 0:
        raise ValueError("Enter an amount greater than zero.")
    if method not in ("Cash", "Easypaisa"):
        raise ValueError("Choose a payment method.")

    path = csv_path()
    try:
        rows, _ = _read_rows(path)
    except FileNotFoundError as exc:
        raise StorageError("The payment sheet is missing. Restart the app to recreate it.") from exc

    for row in rows:
        stored_roll = (row.get("Roll Number") or "").strip().casefold()
        stored_semester = (row.get("Semester") or "").strip().casefold()
        if stored_roll == roll_number.casefold() and stored_semester == semester.casefold():
            raise ValueError("This roll number is already recorded for that semester.")

    number = _next_number(rows)
    saved_image: Path | None = None
    screenshot_note = "Screenshot via email"
    if screenshot_name and screenshot_bytes:
        suffix = Path(screenshot_name).suffix.lower()
        if suffix not in IMAGE_EXTENSIONS:
            suffix = ".png"
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{number:03d}_{_safe_part(name)}_{_safe_part(roll_number)}_{stamp}{suffix}"
        saved_image = screenshot_dir() / filename
        screenshot_note = f"Screenshot: {filename}"

    amount_text = f"{amount:g}"
    row = {
        "S.No": str(number),
        "Name": name,
        "Semester": semester,
        "Roll Number": roll_number,
        "Cash": amount_text if method == "Cash" else "0",
        "Easypaisa": amount_text if method == "Easypaisa" else "0",
        "Total Amount": amount_text,
        "Payment Method": method,
        "Date Paid": date.today().isoformat(),
        "Status": "Paid",
        "Notes": screenshot_note,
    }

    try:
        if saved_image is not None and screenshot_bytes:
            saved_image.write_bytes(screenshot_bytes)
        with path.open("a", encoding="utf-8", newline="") as handle:
            csv.DictWriter(handle, fieldnames=FIELDS, extrasaction="ignore").writerow(row)
    except PermissionError as exc:
        if saved_image is not None:
            saved_image.unlink(missing_ok=True)
        raise StorageError(
            f"Cannot write to {path}. Close the file in Excel, then try again."
        ) from exc
    except OSError as exc:
        if saved_image is not None:
            saved_image.unlink(missing_ok=True)
        raise StorageError(f"Could not save the submission: {exc}") from exc

    return row, saved_image


def append_submission(
    *,
    name: str,
    semester: str,
    roll_number: str,
    amount: float,
    method: str,
    screenshot_name: str | None = None,
    screenshot_bytes: bytes | None = None,
) -> tuple[dict[str, str], Path | None]:
    with _WRITE_LOCK:
        return _append_submission(
            name=name,
            semester=semester,
            roll_number=roll_number,
            amount=amount,
            method=method,
            screenshot_name=screenshot_name,
            screenshot_bytes=screenshot_bytes,
        )
