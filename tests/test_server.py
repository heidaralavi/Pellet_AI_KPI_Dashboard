from pathlib import Path

import pytest
from openpyxl import Workbook

import server


def test_server_module_is_the_only_mcp_server_module() -> None:
    from pathlib import Path

    src_dir = Path(server.__file__).parent
    mcp_modules = [p.name for p in src_dir.glob("*_mcp.py")]

    assert Path(server.__file__).name == "server.py"
    assert mcp_modules == []


def _locations_workbook(path: Path, headers: list[object], rows: list[list[object]]) -> None:
    workbook = Workbook()
    sheet = workbook.active
    sheet.append(headers)
    for row in rows:
        sheet.append(row)
    workbook.save(path)


def test_lists_location_names_in_order_and_preserves_duplicates(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    source = tmp_path / "locations.xlsx"
    _locations_workbook(
        source,
        ["محل استقرار", "LocationName"],
        [["a", "Balling"], ["b", "Crane & Hoist"], ["c", "Balling"]],
    )
    monkeypatch.setattr(server, "LOCATIONS_FILE", source)

    assert server.list_factory_areas() == ["Balling", "Crane & Hoist", "Balling"]


def test_omits_blank_location_names(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    source = tmp_path / "locations.xlsx"
    _locations_workbook(source, ["محل استقرار", "LocationName"], [["a", " Area "], ["b", None], ["c", ""]])
    monkeypatch.setattr(server, "LOCATIONS_FILE", source)

    assert server.list_factory_areas() == ["Area"]


def test_reports_missing_location_name_column(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    source = tmp_path / "locations.xlsx"
    _locations_workbook(source, ["محل استقرار", "WrongName"], [["a", "Area"]])
    monkeypatch.setattr(server, "LOCATIONS_FILE", source)

    with pytest.raises(ValueError, match="LocationName"):
        server.list_factory_areas()


def test_registered_mcp_tool_has_expected_name() -> None:
    import asyncio

    tool = asyncio.run(server.mcp.get_tool("list_factory_areas"))

    assert tool is not None
    assert tool.name == "list_factory_areas"
