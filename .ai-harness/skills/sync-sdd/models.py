"""Data models for OpenSpec + Spec Anchor sync-sdd."""

from pydantic import BaseModel, ConfigDict, Field


class DriftModuleItem(BaseModel):
    model_config = ConfigDict(frozen=True)

    module_id: str
    path: str
    reason: str  # "spec_changed" | "code_changed" | "both_changed" | "target_missing"


class MissingMapPathItem(BaseModel):
    model_config = ConfigDict(frozen=True)

    module_id: str
    contract_or_flow: str
    disk_path: str


class MissingSymbolItem(BaseModel):
    model_config = ConfigDict(frozen=True)

    module_id: str
    symbol: str
    disk_path: str


class OrphanAnchorItem(BaseModel):
    model_config = ConfigDict(frozen=True)

    module_id: str
    anchor: str
    file_path: str
    line: int
    rule_id: str = "SDD-ORPHAN-ANCHOR"


class UnanchoredRuleItem(BaseModel):
    model_config = ConfigDict(frozen=True)

    module_id: str
    target_id: str
    severity: str  # "CRITICAL" | "WARNING" | "INFO" | "CONTRACT"
    rule_id: str = "SDD-UNANCHORED-SPEC"


class PendingChangeItem(BaseModel):
    model_config = ConfigDict(frozen=True)

    change_id: str
    status: str
    pending_tasks: int
    completed_tasks: int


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


class SddSyncReport(BaseModel):
    model_config = ConfigDict(frozen=True)

    modules_checked: int = 0
    total_modules: int = 0
    total_changes: int = 0
    present: int = 0
    pending: int = 0
    diverged: int = 0
    drift_detected: bool = False
    drift_modules: list[DriftModuleItem] = Field(default_factory=list)
    missing_map_paths: list[MissingMapPathItem] = Field(default_factory=list)
    missing_symbols: list[MissingSymbolItem] = Field(default_factory=list)
    orphan_anchors: list[OrphanAnchorItem] = Field(default_factory=list)
    unanchored_rules: list[UnanchoredRuleItem] = Field(default_factory=list)
    pending_changes: list[PendingChangeItem] = Field(default_factory=list)
    items: list[SddSyncItem] = Field(default_factory=list)
    is_successful: bool = True
