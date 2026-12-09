from pathlib import Path

from openpyxl import Workbook

from pelletpulse_excel import read_excel


def _workbook(path: Path, headers: list[object], row: list[object]) -> None:
    workbook = Workbook()
    sheet = workbook.active
    sheet.append(headers)
    sheet.append(row)
    workbook.save(path)


def test_duplicate_headers_get_deterministic_names(tmp_path: Path) -> None:
    source = tmp_path / "duplicate.xlsx"
    _workbook(source, ["کد دستگاه", "کد دستگاه", "کد دستگاه__2"], ["uuid", "serial", "other"])

    result = read_excel(source)

    assert list(result.columns) == ["کد دستگاه", "کد دستگاه__2", "کد دستگاه__2__2"]
    assert result.iloc[0].tolist() == ["uuid", "serial", "other"]
    assert result.attrs["original_headers"] == ("کد دستگاه", "کد دستگاه", "کد دستگاه__2")


def test_blank_and_pandas_unnamed_headers_get_safe_names(tmp_path: Path) -> None:
    source = tmp_path / "blank.xlsx"
    _workbook(source, ["Name", None, "Unnamed: 2", " Value  "], ["A", "B", "C", "D"])

    result = read_excel(source)

    assert list(result.columns) == ["Name", "unnamed_column_2", "unnamed_column_3", "Value"]
    assert result.iloc[0].tolist() == ["A", "B", "C", "D"]


def test_cached_excel_reader_returns_independent_frames(monkeypatch, tmp_path: Path) -> None:
    import pelletpulse_excel

    source = tmp_path / "cached.xlsx"
    _workbook(source, ["Name"], ["source"])
    pelletpulse_excel._read_excel_frame_cached.cache_clear()

    first = read_excel(source)
    first.loc[0, "Name"] = "mutated"
    second = read_excel(source)

    assert second.loc[0, "Name"] == "source"
    assert pelletpulse_excel._read_excel_frame_cached.cache_info().hits == 1


def test_empty_workbook_is_rejected_with_a_clear_error(tmp_path: Path) -> None:
    source = tmp_path / "empty.xlsx"
    Workbook().save(source)

    import pytest

    with pytest.raises(ValueError, match="empty or has no header row|no worksheets"):
        read_excel(source)


def test_corrupt_workbook_is_rejected_with_a_clear_error(tmp_path: Path) -> None:
    source = tmp_path / "corrupt.xlsx"
    source.write_bytes(b"not an Excel workbook")

    import pytest

    with pytest.raises(ValueError, match="Unable to read Excel workbook"):
        read_excel(source)


def test_current_assets_duplicate_header_is_preserved_without_suffix_loss() -> None:
    source = Path("data/AI_02_Assets.xlsx")
    if not source.exists():
        return

    result = read_excel(source)

    assert result.columns.tolist()[:3] == ["کد دستگاه", "کد دستگاه__2", "TagNo"]
    assert result.shape == (2785, 27)
