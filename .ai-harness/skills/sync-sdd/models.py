"""Data models for OpenSpec + Spec Anchor sync-sdd."""

from pydantic import BaseModel, ConfigDict, Field


class SddSyncItem(BaseModel):
    model_config = ConfigDict(frozen=True)

    item_type: str  # "module" | "change"
    item_id: str
    path: str
    target: str = ""
    status: str
    sync_state: str  # "PRESENT" | "PENDING_TASKS" | "READY_TO_CONSOLIDATE" | "DIVERGED" | "MISSING" | "N/A"
    details: str = ""
    pending_tasks: int = 0
    completed_tasks: int = 0
    drift_detected: bool = False
    drift_reason: str = ""
    missing_map_paths: list[str] = Field(default_factory=list)
    missing_test_paths: list[str] = Field(default_factory=list)
    directory_map_paths: list[str] = Field(default_factory=list)
    missing_symbols: list[str] = Field(default_factory=list)
    orphan_anchors: list[dict[str, str]] = Field(default_factory=list)
    unanchored_rules: list[str] = Field(default_factory=list)
    anchor_stuffing_warnings: list[str] = Field(default_factory=list)


class SddSyncReport(BaseModel):
    model_config = ConfigDict(frozen=True)

    modules_checked: int
    total_modules: int
    total_changes: int
    present: int
    pending: int
    diverged: int
    drift_detected: bool = False
    drift_modules: list[str] = Field(default_factory=list)
    missing_map_paths: list[dict[str, str]] = Field(default_factory=list)
    missing_test_paths: list[dict[str, str]] = Field(default_factory=list)
    directory_map_paths: list[dict[str, str]] = Field(default_factory=list)
    missing_symbols: list[dict[str, str]] = Field(default_factory=list)
    orphan_anchors: list[dict[str, str]] = Field(default_factory=list)
    unanchored_rules: list[dict[str, str]] = Field(default_factory=list)
    anchor_stuffing_warnings: list[dict[str, str]] = Field(default_factory=list)
    uncovered_source_dirs: list[str] = Field(default_factory=list)
    uncovered_source_files: list[str] = Field(default_factory=list)
    pending_changes: list[dict[str, object]] = Field(default_factory=list)
    items: list[SddSyncItem] = Field(default_factory=list)
    is_successful: bool = True
