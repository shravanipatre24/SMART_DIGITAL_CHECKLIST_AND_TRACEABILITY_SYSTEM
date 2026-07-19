import json
import logging
from datetime import datetime
from functools import lru_cache
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)

DEFAULT_FORM_TEMPLATE = "form.html"
DEFAULT_MANIFEST_TEMPLATE = "dynamic_form.html"


def _now_iso() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _as_posix(path: Path) -> str:
    return str(path).replace("\\", "/")


def _slug_from_path(path: Path) -> str:
    return path.stem


def _coerce_manifest(raw) -> dict:
    """Support the new object manifest and the previous flat list manifest."""
    if isinstance(raw, dict):
        checklists = raw.get("checklists", [])
        if not isinstance(checklists, list):
            checklists = []
        return {
            "generated_at": raw.get("generated_at") or _now_iso(),
            "checklists": checklists,
        }

    if isinstance(raw, list):
        return {
            "generated_at": _now_iso(),
            "checklists": raw,
        }

    return {"generated_at": _now_iso(), "checklists": []}


class ChecklistService:
<<<<<<< HEAD
    """Service layer for checklist management."""
    
    def __init__(self, schema_dir: Path, template_dir: Path):
        self._schema_dir = schema_dir
        self._template_dir = template_dir
        self._base_dir = schema_dir.parent.parent
        self._manifest_cache = None
    
    def _load_manifest(self) -> list[dict]:
        """Load manifest with caching."""
        if self._manifest_cache is None:
            manifest_path = self._schema_dir / "manifest.json"
            if manifest_path.exists():
                try:
                    self._manifest_cache = json.loads(
                        manifest_path.read_text(encoding="utf-8")
                    )
                except (json.JSONDecodeError, IOError) as e:
                    logger.error(f"Failed to load manifest: {e}")
                    self._manifest_cache = []
            else:
                self._manifest_cache = []
        return self._manifest_cache
    
    def invalidate_cache(self):
        """Invalidate manifest cache."""
        self._manifest_cache = None
        self.get_all_checklists.cache_clear()
    
    @lru_cache(maxsize=32)
    def get_all_checklists(self) -> list[dict]:
        """Get all checklists from manifest."""
        return self._load_manifest()
    
    def get_checklist_by_slug(self, slug: str) -> Optional[dict]:
        """Get a specific checklist by slug."""
        manifest = self._load_manifest()
        for entry in manifest:
            if entry.get("slug") == slug:
                return entry
        return None
    
    def get_schema(self, slug: str) -> Optional[dict]:
        """Get checklist schema — always reads fresh from disk (no cache)."""
        entry = self.get_checklist_by_slug(slug)
=======
    """Manifest-driven service layer for checklist discovery and schemas."""

    def __init__(self, schema_dir: Path, template_dir: Path, manifest_path: Optional[Path] = None):
        self._schema_dir = Path(schema_dir)
        self._template_dir = Path(template_dir)
        self._base_dir = self._schema_dir.parent.parent
        self._manifest_path = Path(manifest_path) if manifest_path else self._base_dir / "data" / "manifest.json"
        self._legacy_manifest_path = self._schema_dir / "manifest.json"
        self._manifest_cache: Optional[dict] = None

    def load_manifest(self, regenerate_on_error: bool = True) -> dict:
        """Load manifest as the single source of truth, rebuilding it when needed."""
        if self._manifest_cache is not None:
            return self._manifest_cache

        for path in (self._manifest_path, self._legacy_manifest_path):
            if not path.exists():
                continue
            try:
                self._manifest_cache = self._normalize_manifest(_coerce_manifest(json.loads(path.read_text(encoding="utf-8"))))
                if path != self._manifest_path:
                    self.save_manifest(self._manifest_cache)
                return self._manifest_cache
            except (json.JSONDecodeError, OSError) as exc:
                logger.error("Failed to load manifest %s: %s", path, exc)

        if regenerate_on_error:
            self._manifest_cache = self.rebuild_manifest_from_disk()
            return self._manifest_cache

        self._manifest_cache = {"generated_at": _now_iso(), "checklists": []}
        return self._manifest_cache

    def save_manifest(self, manifest: Optional[dict] = None) -> dict:
        manifest = self._normalize_manifest(manifest or self.load_manifest(regenerate_on_error=False))
        self._manifest_path.parent.mkdir(parents=True, exist_ok=True)
        self._manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        self._manifest_cache = manifest
        self.get_all_checklists.cache_clear()
        return manifest

    def register_checklist(self, entry: dict, save: bool = True) -> dict:
        """Add or update one checklist entry, de-duplicated by id."""
        manifest = self.load_manifest(regenerate_on_error=False)
        normalized = self._normalize_entry(entry)
        checklists = manifest.setdefault("checklists", [])

        for index, existing in enumerate(checklists):
            if (existing.get("id") or existing.get("slug")) == normalized["id"]:
                merged = {**existing, **normalized}
                checklists[index] = self._normalize_entry(merged)
                break
        else:
            checklists.append(normalized)

        manifest["generated_at"] = _now_iso()
        manifest["checklists"] = sorted(checklists, key=lambda item: (item.get("category", ""), item.get("title", "")))
        if save:
            self.save_manifest(manifest)
        else:
            self._manifest_cache = self._normalize_manifest(manifest)
            self.get_all_checklists.cache_clear()
        return normalized

    @lru_cache(maxsize=1)
    def get_all_checklists(self, active_only: bool = True) -> list[dict]:
        checklists = list(self.load_manifest().get("checklists", []))
        if active_only:
            checklists = [entry for entry in checklists if entry.get("active", True)]
        return checklists

    def get_checklist_by_id(self, checklist_id: str, active_only: bool = False) -> Optional[dict]:
        for entry in self.get_all_checklists(active_only=active_only):
            if checklist_id in {entry.get("id"), entry.get("slug")}:
                return entry
        return None

    def get_checklist_by_slug(self, slug: str) -> Optional[dict]:
        return self.get_checklist_by_id(slug)

    def get_schema(self, checklist_id: str) -> Optional[dict]:
        entry = self.get_checklist_by_id(checklist_id)
>>>>>>> 630d398a76bf63b4cad802fe76af1d6428f1fa40
        if not entry:
            return None

        schema_path = entry.get("json_path") or entry.get("schema_path")
        if not schema_path:
            return None
<<<<<<< HEAD
        
        full_path = self._resolve_manifest_path(schema_path, self._schema_dir)
        
        if full_path.exists():
            try:
                return json.loads(full_path.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, IOError) as e:
                logger.error(f"Failed to load schema for {slug}: {e}")
        return None
    
    def get_template(self, slug: str) -> Optional[dict]:
        """Get checklist template."""
        entry = self.get_checklist_by_slug(slug)
=======

        full_path = self._resolve_manifest_path(schema_path, self._schema_dir)
        try:
            data = json.loads(full_path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            logger.error("Checklist definition missing for %s: %s", checklist_id, full_path)
            return None
        except (json.JSONDecodeError, OSError) as exc:
            logger.error("Checklist definition invalid for %s: %s", checklist_id, exc)
            return None

        return data if isinstance(data, dict) else None

    def get_template(self, checklist_id: str) -> Optional[dict]:
        entry = self.get_checklist_by_id(checklist_id)
>>>>>>> 630d398a76bf63b4cad802fe76af1d6428f1fa40
        if not entry:
            return None

        template_path = entry.get("unfilled_path") or entry.get("template_path")
        if not template_path:
            return {"metadata": {}, "sections": [], "summary": {}}
<<<<<<< HEAD
        
        full_path = self._resolve_manifest_path(template_path, self._template_dir)
        
        if full_path.exists():
            try:
                return json.loads(full_path.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, IOError) as e:
                logger.error(f"Failed to load template for {slug}: {e}")
        
        return {"metadata": {}, "sections": [], "summary": {}}

    def _resolve_manifest_path(self, manifest_path: str, default_dir: Path) -> Path:
        """Resolve manifest paths written relative to project root or a data subdir."""
=======

        full_path = self._resolve_manifest_path(template_path, self._template_dir)
        try:
            data = json.loads(full_path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            logger.warning("Unfilled checklist template missing for %s: %s", checklist_id, full_path)
            return {"metadata": {}, "sections": [], "summary": {}}
        except (json.JSONDecodeError, OSError) as exc:
            logger.error("Unfilled checklist template invalid for %s: %s", checklist_id, exc)
            return {"metadata": {}, "sections": [], "summary": {}}

        return data if isinstance(data, dict) else {"metadata": {}, "sections": [], "summary": {}}

    def get_excel_template_name(self, checklist_id: str) -> Optional[str]:
        entry = self.get_checklist_by_id(checklist_id, active_only=False)
        if not entry:
            return None
        excel_path = entry.get("excel_template") or entry.get("source_workbook")
        return Path(excel_path).name if excel_path else None

    def rebuild_manifest_from_disk(self) -> dict:
        """Fallback index builder used when manifest is missing or corrupt."""
        manifest = {"generated_at": _now_iso(), "checklists": []}
        if not self._schema_dir.exists():
            self._manifest_cache = manifest
            self.save_manifest(manifest)
            return manifest

        for schema_path in sorted(self._schema_dir.rglob("*.json")):
            if schema_path.name == "manifest.json":
                continue
            try:
                schema = json.loads(schema_path.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, OSError) as exc:
                logger.warning("Skipping invalid checklist definition %s: %s", schema_path, exc)
                continue

            if not isinstance(schema, dict):
                continue

            checklist_id = schema.get("slug") or _slug_from_path(schema_path)
            rel_schema = schema_path.relative_to(self._base_dir)
            rel_template = self._template_dir / schema_path.relative_to(self._schema_dir)
            entry = {
                "id": checklist_id,
                "slug": checklist_id,
                "title": schema.get("title") or schema.get("machine_type") or checklist_id.replace("_", " ").title(),
                "category": schema.get("category") or schema_path.parent.name.replace("_", " ").title(),
                "json_path": _as_posix(rel_schema),
                "unfilled_path": _as_posix(rel_template.relative_to(self._base_dir)) if rel_template.exists() else "",
                "excel_template": schema.get("excel_template") or schema.get("source_workbook", ""),
                "template": DEFAULT_MANIFEST_TEMPLATE,
                "active": True,
                "form_path": f"/checklist/{checklist_id}",
            }
            manifest["checklists"].append(self._normalize_entry(entry))

        manifest["checklists"] = sorted(manifest["checklists"], key=lambda item: (item.get("category", ""), item.get("title", "")))
        self._manifest_cache = manifest
        self.save_manifest(manifest)
        return manifest

    def invalidate_cache(self):
        self._manifest_cache = None
        self.get_all_checklists.cache_clear()

    def _normalize_manifest(self, manifest: dict) -> dict:
        normalized = _coerce_manifest(manifest)
        entries = {}
        for entry in normalized.get("checklists", []):
            if isinstance(entry, dict):
                item = self._normalize_entry(entry)
                entries[item["id"]] = item
        normalized["checklists"] = sorted(entries.values(), key=lambda item: (item.get("category", ""), item.get("title", "")))
        return normalized

    def _normalize_entry(self, entry: dict) -> dict:
        checklist_id = entry.get("id") or entry.get("slug")
        if not checklist_id:
            path_value = entry.get("json_path") or entry.get("schema_path") or "checklist"
            checklist_id = Path(path_value).stem

        json_path = entry.get("json_path") or entry.get("schema_path") or ""
        unfilled_path = entry.get("unfilled_path") or entry.get("template_path") or ""
        template_name = entry.get("template") or DEFAULT_MANIFEST_TEMPLATE

        normalized = {
            **entry,
            "id": checklist_id,
            "slug": entry.get("slug") or checklist_id,
            "title": entry.get("title") or entry.get("machine_type") or checklist_id.replace("_", " ").title(),
            "category": entry.get("category") or "General Checklist",
            "json_path": json_path,
            "unfilled_path": unfilled_path,
            "excel_template": entry.get("excel_template") or entry.get("source_workbook", ""),
            "template": template_name,
            "active": entry.get("active", True),
            "form_path": entry.get("form_path") or f"/checklist/{checklist_id}",
        }
        normalized.setdefault("schema_path", normalized["json_path"])
        normalized.setdefault("template_path", normalized["unfilled_path"])
        normalized.setdefault("source_workbook", Path(normalized["excel_template"]).name if normalized["excel_template"] else "")
        return normalized

    def _resolve_manifest_path(self, manifest_path: str, default_dir: Path) -> Path:
>>>>>>> 630d398a76bf63b4cad802fe76af1d6428f1fa40
        path = Path(manifest_path)
        if path.is_absolute():
            return path

        root_relative = self._base_dir / path
<<<<<<< HEAD
        if root_relative.exists():
            return root_relative

        return default_dir / path
    
=======
        if root_relative.exists() or str(path).startswith("data/"):
            return root_relative

        return default_dir / path

>>>>>>> 630d398a76bf63b4cad802fe76af1d6428f1fa40
    def validate_submission(self, payload: dict) -> tuple[bool, str]:
        if not payload:
            return False, "Payload is required"

        for key in ["metadata", "sections", "summary"]:
            if key not in payload:
                return False, f"Missing required key: {key}"

        metadata = payload.get("metadata", {})
        if not isinstance(metadata, dict):
            return False, "Metadata must be a dictionary"

        sections = payload.get("sections", [])
        if not isinstance(sections, list):
            return False, "Sections must be a list"

        auto_ids = {
            "date", "set_up_start_time", "set_up_end_time", "total_set_up_time",
            "summary_shift_start_up_check_list_name_sign_of_approving_cell_coordinator",
            "summary_end_of_shift_check_points_name_sign_of_approving_cell_coordinator",
            "set_up_approved_by_cc", "set_up_approved_time",
            "summary_approved_by_cc",  # FPA — filled by supervisor on approval
        }
        for idx, section in enumerate(sections):
            if not isinstance(section, dict):
                return False, f"Section {idx} must be a dictionary"
            if "title" not in section:
                return False, f"Section {idx} missing title"
            if "items" not in section:
                return False, f"Section {idx} missing items"
<<<<<<< HEAD
            # Ensure every item has a non-empty value
            # Skip auto-managed and supervisor signature fields
            _auto_ids = {
                "date", "set_up_start_time", "set_up_end_time",
                "summary_shift_start_up_check_list_name_sign_of_approving_cell_coordinator",
                "summary_end_of_shift_check_points_name_sign_of_approving_cell_coordinator",
                "set_up_approved_by_cc", "set_up_approved_time",
            }
            for item in section.get("items", []):
                item_id = item.get("id", "")
                if item_id in _auto_ids or item_id.endswith("_signature_png"):
=======
            for item in section.get("items", []):
                item_id = item.get("id", "")
                if item_id in auto_ids or item_id.endswith("_signature_png"):
>>>>>>> 630d398a76bf63b4cad802fe76af1d6428f1fa40
                    continue
                val = str(item.get("value", "")).strip()
                if not val:
                    label = item_id or f"item in section '{section['title']}'"
<<<<<<< HEAD
                    return False, f"Field '{label}' in section '{section['title']}' is required"        
        # Validate summary
        summary = payload.get("summary", {})
        if not isinstance(summary, dict):
=======
                    return False, f"Field '{label}' in section '{section['title']}' is required"

        if not isinstance(payload.get("summary", {}), dict):
>>>>>>> 630d398a76bf63b4cad802fe76af1d6428f1fa40
            return False, "Summary must be a dictionary"

        return True, ""


<<<<<<< HEAD
def create_checklist_service(schema_dir: Path, template_dir: Path) -> ChecklistService:
    """Factory function to create ChecklistService."""
    return ChecklistService(schema_dir, template_dir)
=======
def create_checklist_service(schema_dir: Path, template_dir: Path, manifest_path: Optional[Path] = None) -> ChecklistService:
    return ChecklistService(schema_dir, template_dir, manifest_path)


_default_service: Optional[ChecklistService] = None


def _get_default_service() -> ChecklistService:
    global _default_service
    if _default_service is None:
        root = Path(__file__).resolve().parents[1]
        _default_service = ChecklistService(root / "data" / "checklists", root / "data" / "unfilled", root / "data" / "manifest.json")
    return _default_service


def load_manifest() -> dict:
    return _get_default_service().load_manifest()


def save_manifest(manifest: Optional[dict] = None) -> dict:
    return _get_default_service().save_manifest(manifest)


def register_checklist(entry: dict, save: bool = True) -> dict:
    return _get_default_service().register_checklist(entry, save=save)


def get_all_checklists(active_only: bool = True) -> list[dict]:
    return _get_default_service().get_all_checklists(active_only=active_only)


def get_checklist_by_id(checklist_id: str) -> Optional[dict]:
    return _get_default_service().get_checklist_by_id(checklist_id)
>>>>>>> 630d398a76bf63b4cad802fe76af1d6428f1fa40
