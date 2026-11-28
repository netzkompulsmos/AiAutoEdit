"""
Template Manager for Video Template Cloner (v2.0).
Handles:
- Loading, saving, and versioning template definitions (templates/<name>/template.json)
- Full declarative schema validation (v2.0)
- Template lifecycle operations: List, Use, Rename, Duplicate, Delete, Export (zip), Import (zip)
- Placeholder field substitutions
"""

import os
import json
import shutil
import zipfile
import time
from datetime import datetime
from typing import Dict, Any, List, Optional

from core.schema import validate_template
from core.render_engine import upgrade_template_to_v2


DEFAULT_FIELDS = {
    "SONG_TITLE": "Midnight Echoes",
    "ARTIST": "Neon Horizon",
    "EDITOR": "@aesthetic_vibes",
    "PHOTO": "sample_assets/sample_cover.jpg"
}

DEFAULT_SETTINGS = {
    "zoom_strength": 1.15,
    "tilt_strength": 5.0,
    "glow_intensity": 1.2,
    "glitch_intensity": 1.0,
    "font_size": 42
}


class TemplateManager:
    """Manages template storage, schema validation, packaging, and lifecycle operations."""

    def __init__(self, templates_dir: str = "templates"):
        self.templates_dir = os.path.abspath(templates_dir)
        os.makedirs(self.templates_dir, exist_ok=True)

    def get_template_dir(self, name: str) -> str:
        return os.path.join(self.templates_dir, name)

    def get_template_path(self, name: str) -> str:
        return os.path.join(self.templates_dir, name, "template.json")

    def get_thumbnail_path(self, name: str) -> Optional[str]:
        tdir = self.get_template_dir(name)
        # Check thumbnail.jpg
        t_jpg = os.path.join(tdir, "thumbnail.jpg")
        if os.path.exists(t_jpg):
            return t_jpg
        # Check reference_frames or frames
        for fdir in ["reference_frames", "frames"]:
            fp = os.path.join(tdir, fdir, "frame_0001.jpg")
            if os.path.exists(fp):
                return fp
        return None

    def list_templates(self) -> List[str]:
        """Returns names of all available saved templates."""
        if not os.path.exists(self.templates_dir):
            return []
        templates = []
        for d in os.listdir(self.templates_dir):
            tpath = self.get_template_path(d)
            if os.path.exists(tpath):
                templates.append(d)
        return sorted(templates)

    def list_templates_metadata(self) -> List[Dict[str, Any]]:
        """Returns full metadata (name, thumbnail, dimensions, duration, date, size) for all saved templates."""
        items = []
        for name in self.list_templates():
            tdir = self.get_template_dir(name)
            tpath = self.get_template_path(name)
            thumb = self.get_thumbnail_path(name)

            # Compute folder size
            total_size = 0
            for root, _, files in os.walk(tdir):
                for f in files:
                    fp = os.path.join(root, f)
                    total_size += os.path.getsize(fp)

            mtime = os.path.getmtime(tpath)
            mod_date = datetime.fromtimestamp(mtime).strftime("%Y-%m-%d %H:%M")

            try:
                with open(tpath, "r", encoding="utf-8") as f:
                    tdata = json.load(f)
            except Exception:
                tdata = {}

            canvas = tdata.get("canvas", tdata.get("format", {}))
            w = canvas.get("width", 1080)
            h = canvas.get("height", 1920)
            fps = canvas.get("fps", 30.0)

            items.append({
                "name": name,
                "thumbnail": thumb,
                "width": w,
                "height": h,
                "fps": fps,
                "duration_rule": canvas.get("duration_rule", "match_song"),
                "version": tdata.get("version", "2.0"),
                "description": tdata.get("description", "Aesthetic video edit template"),
                "date": mod_date,
                "size_kb": round(total_size / 1024.0, 1),
                "num_scenes": len(tdata.get("timeline", tdata.get("scenes", [])))
            })

        return sorted(items, key=lambda x: x["name"])

    def load_template(self, name: str) -> Dict[str, Any]:
        """Loads and auto-upgrades a template to v2.0."""
        tpath = self.get_template_path(name)
        if not os.path.exists(tpath):
            raise FileNotFoundError(f"Template '{name}' not found at {tpath}")

        with open(tpath, "r", encoding="utf-8") as f:
            data = json.load(f)

        data = upgrade_template_to_v2(data)
        data["name"] = name
        return data

    def save_template(self, name: str, data: Dict[str, Any]) -> str:
        """Saves template data to templates/<name>/template.json."""
        tdir = self.get_template_dir(name)
        os.makedirs(tdir, exist_ok=True)
        os.makedirs(os.path.join(tdir, "reference_frames"), exist_ok=True)
        os.makedirs(os.path.join(tdir, "assets"), exist_ok=True)

        data["name"] = name
        data["version"] = "2.0"

        # Validate against Schema
        is_valid, err = validate_template(data)
        if not is_valid:
            print(f"Warning: template '{name}' schema warning: {err}")

        tpath = self.get_template_path(name)
        with open(tpath, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        return tpath

    def rename_template(self, old_name: str, new_name: str) -> str:
        """Renames a template folder."""
        old_dir = self.get_template_dir(old_name)
        new_dir = self.get_template_dir(new_name)
        if not os.path.exists(old_dir):
            raise FileNotFoundError(f"Template '{old_name}' not found.")
        if os.path.exists(new_dir):
            raise FileExistsError(f"Target template '{new_name}' already exists.")

        os.rename(old_dir, new_dir)
        # Update name inside template.json
        tpath = self.get_template_path(new_name)
        if os.path.exists(tpath):
            with open(tpath, "r", encoding="utf-8") as f:
                tdata = json.load(f)
            tdata["name"] = new_name
            with open(tpath, "w", encoding="utf-8") as f:
                json.dump(tdata, f, indent=2, ensure_ascii=False)
        return new_name

    def duplicate_template(self, name: str, copy_name: Optional[str] = None) -> str:
        """Duplicates a template folder."""
        src_dir = self.get_template_dir(name)
        if not os.path.exists(src_dir):
            raise FileNotFoundError(f"Source template '{name}' not found.")

        target_name = copy_name or f"{name}_copy"
        target_dir = self.get_template_dir(target_name)
        counter = 1
        while os.path.exists(target_dir):
            target_name = f"{name}_copy_{counter}"
            target_dir = self.get_template_dir(target_name)
            counter += 1

        shutil.copytree(src_dir, target_dir)
        tpath = self.get_template_path(target_name)
        if os.path.exists(tpath):
            with open(tpath, "r", encoding="utf-8") as f:
                tdata = json.load(f)
            tdata["name"] = target_name
            with open(tpath, "w", encoding="utf-8") as f:
                json.dump(tdata, f, indent=2, ensure_ascii=False)
        return target_name

    def delete_template(self, name: str) -> bool:
        """Deletes a template and its assets."""
        tdir = self.get_template_dir(name)
        if os.path.exists(tdir):
            shutil.rmtree(tdir)
            return True
        return False

    def export_template_zip(self, name: str, output_zip_path: Optional[str] = None) -> str:
        """Exports a template folder as a portable .zip archive."""
        tdir = self.get_template_dir(name)
        if not os.path.exists(tdir):
            raise FileNotFoundError(f"Template '{name}' not found.")

        zip_path = output_zip_path or os.path.join(self.templates_dir, f"{name}.zip")
        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
            for root, _, files in os.walk(tdir):
                for f in files:
                    fp = os.path.join(root, f)
                    arcname = os.path.relpath(fp, self.templates_dir)
                    zf.write(fp, arcname)
        return zip_path

    def import_template_zip(self, zip_path: str, target_name: Optional[str] = None) -> str:
        """Imports a template folder from a .zip archive."""
        if not os.path.exists(zip_path):
            raise FileNotFoundError(f"Zip file not found: {zip_path}")

        with zipfile.ZipFile(zip_path, "r") as zf:
            namelist = zf.namelist()
            root_dirs = set(p.split("/")[0] for p in namelist if "/" in p)
            first_dir = next(iter(root_dirs), os.path.splitext(os.path.basename(zip_path))[0])
            name = target_name or first_dir
            dest_dir = self.get_template_dir(name)
            os.makedirs(dest_dir, exist_ok=True)
            for member in zf.infolist():
                # Extract stripping root directory if needed
                parts = member.filename.split("/")
                if len(parts) > 1:
                    rel_p = "/".join(parts[1:])
                    if rel_p:
                        target_p = os.path.join(dest_dir, rel_p)
                        if member.is_dir():
                            os.makedirs(target_p, exist_ok=True)
                        else:
                            os.makedirs(os.path.dirname(target_p), exist_ok=True)
                            with zf.open(member) as s, open(target_p, "wb") as d:
                                shutil.copyfileobj(s, d)

        # Ensure template.json exists
        tpath = self.get_template_path(name)
        if not os.path.exists(tpath):
            raise RuntimeError(f"Imported zip did not contain a valid template.json for '{name}'")

        return name

    @staticmethod
    def substitute_fields(text: str, fields: Dict[str, str]) -> str:
        """Substitutes placeholders like {SONG_TITLE} in text."""
        if not text:
            return ""
        result = text
        for key, val in fields.items():
            result = result.replace(f"{{{key}}}", str(val))
            result = result.replace(f"%{key}%", str(val))
        return result
