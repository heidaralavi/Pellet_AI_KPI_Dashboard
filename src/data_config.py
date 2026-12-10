"""Shared, immutable paths for PelletPulse source workbooks."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parents[1] / "data"


@dataclass(frozen=True)
class DataConfig:
    """Resolved workbook paths used by analysis services and protocol adapters."""

    assets_file: Path
    work_orders_file: Path
    asset_components_file: Path
    calendar_file: Path
    locations_file: Path
    work_order_statuses_file: Path
    work_order_types_file: Path
    parts_file: Path = DATA_DIR / "AI_06_Parts.xlsx"
    units_file: Path = DATA_DIR / "AI_07_Units.xlsx"
    work_order_material_plan_file: Path = DATA_DIR / "AI_11_WorkOrderMaterialPlan.xlsx"
    material_issues_file: Path = DATA_DIR / "AI_12_MaterialIssues.xlsx"

    @classmethod
    def from_environment(cls) -> DataConfig:
        """Build the shared configuration from current environment variables."""
        return cls(
            assets_file=_path("PELLETPULSE_ASSETS_FILE", "AI_02_Assets.xlsx"),
            work_orders_file=_path("PELLETPULSE_WORK_ORDERS_FILE", "AI_08_WorkOrders.xlsx"),
            asset_components_file=_path("PELLETPULSE_ASSET_COMPONENTS_FILE", "AI_32_AssetComponent.xlsx"),
            calendar_file=_path("PELLETPULSE_CALENDAR_FILE", "AI_01_Calendar.xlsx"),
            locations_file=_path("PELLETPULSE_LOCATIONS_FILE", "AI_18_Locations.xlsx"),
            work_order_statuses_file=_path("PELLETPULSE_WORK_ORDER_STATUSES_FILE", "AI_04_WorkOrderStatuses.xlsx"),
            work_order_types_file=_path("PELLETPULSE_WORK_ORDER_TYPES_FILE", "AI_03_WorkOrderTypes.xlsx"),
            parts_file=_path("PELLETPULSE_PARTS_FILE", "AI_06_Parts.xlsx"),
            units_file=_path("PELLETPULSE_UNITS_FILE", "AI_07_Units.xlsx"),
            work_order_material_plan_file=_path("PELLETPULSE_WORK_ORDER_MATERIAL_PLAN_FILE", "AI_11_WorkOrderMaterialPlan.xlsx"),
            material_issues_file=_path("PELLETPULSE_MATERIAL_ISSUES_FILE", "AI_12_MaterialIssues.xlsx"),
        )


def _path(variable: str, default_name: str) -> Path:
    return Path(os.environ.get(variable, DATA_DIR / default_name)).expanduser().resolve()


DEFAULT_DATA_CONFIG = DataConfig.from_environment()
