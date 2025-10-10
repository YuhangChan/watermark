"""Template manager for saving and loading watermark configurations."""

import json
from pathlib import Path
from typing import Optional, List, Dict, Any
from dataclasses import asdict
from datetime import datetime


class TemplateManager:
    """Manages watermark configuration templates."""

    CONFIG_DIR = "config"
    TEMPLATES_DIR = "templates"
    SETTINGS_FILE = "app_settings.json"
    LAST_CONFIG_FILE = "last_config.json"

    def __init__(self, base_path: Optional[Path] = None):
        """
        Initialize template manager.

        Args:
            base_path: Base directory for config storage. Defaults to current directory.
        """
        if base_path is None:
            base_path = Path.cwd()

        self.base_path = base_path
        self.config_dir = base_path / self.CONFIG_DIR
        self.templates_dir = self.config_dir / self.TEMPLATES_DIR
        self.settings_file = self.config_dir / self.SETTINGS_FILE
        self.last_config_file = self.config_dir / self.LAST_CONFIG_FILE

        self._ensure_directories()

    def _ensure_directories(self):
        """Ensure config and templates directories exist."""
        self.config_dir.mkdir(exist_ok=True)
        self.templates_dir.mkdir(exist_ok=True)

    def save_template(self, name: str, config_data: Dict[str, Any]) -> bool:
        """
        Save a configuration template.

        Args:
            name: Template name.
            config_data: Configuration data dictionary.

        Returns:
            True if successful, False otherwise.
        """
        try:
            template_file = self.templates_dir / f"{name}.json"
            template_data = {
                "name": name,
                "created_at": datetime.now().isoformat(),
                "config": config_data
            }
            with open(template_file, 'w', encoding='utf-8') as f:
                json.dump(template_data, f, indent=2, ensure_ascii=False)
            return True
        except Exception as e:
            print(f"Error saving template: {e}")
            return False

    def load_template(self, name: str) -> Optional[Dict[str, Any]]:
        """
        Load a configuration template.

        Args:
            name: Template name.

        Returns:
            Configuration data dictionary or None if not found.
        """
        try:
            template_file = self.templates_dir / f"{name}.json"
            if not template_file.exists():
                return None

            with open(template_file, 'r', encoding='utf-8') as f:
                template_data = json.load(f)
            return template_data.get("config")
        except Exception as e:
            print(f"Error loading template: {e}")
            return None

    def delete_template(self, name: str) -> bool:
        """
        Delete a configuration template.

        Args:
            name: Template name.

        Returns:
            True if successful, False otherwise.
        """
        try:
            template_file = self.templates_dir / f"{name}.json"
            if template_file.exists():
                template_file.unlink()
                return True
            return False
        except Exception as e:
            print(f"Error deleting template: {e}")
            return False

    def list_templates(self) -> List[Dict[str, Any]]:
        """
        List all available templates.

        Returns:
            List of template info dictionaries.
        """
        templates = []
        try:
            for template_file in self.templates_dir.glob("*.json"):
                with open(template_file, 'r', encoding='utf-8') as f:
                    template_data = json.load(f)
                    templates.append({
                        "name": template_data.get("name"),
                        "created_at": template_data.get("created_at"),
                        "file": template_file.name
                    })
        except Exception as e:
            print(f"Error listing templates: {e}")

        return sorted(templates, key=lambda x: x.get("created_at", ""), reverse=True)

    def save_last_config(self, config_data: Dict[str, Any]) -> bool:
        """
        Save the last used configuration.

        Args:
            config_data: Configuration data dictionary.

        Returns:
            True if successful, False otherwise.
        """
        try:
            with open(self.last_config_file, 'w', encoding='utf-8') as f:
                json.dump(config_data, f, indent=2, ensure_ascii=False)
            return True
        except Exception as e:
            print(f"Error saving last config: {e}")
            return False

    def load_last_config(self) -> Optional[Dict[str, Any]]:
        """
        Load the last used configuration.

        Returns:
            Configuration data dictionary or None if not found.
        """
        try:
            if not self.last_config_file.exists():
                return None

            with open(self.last_config_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            print(f"Error loading last config: {e}")
            return None

    def save_app_settings(self, settings: Dict[str, Any]) -> bool:
        """
        Save application settings.

        Args:
            settings: Settings dictionary.

        Returns:
            True if successful, False otherwise.
        """
        try:
            with open(self.settings_file, 'w', encoding='utf-8') as f:
                json.dump(settings, f, indent=2, ensure_ascii=False)
            return True
        except Exception as e:
            print(f"Error saving app settings: {e}")
            return False

    def load_app_settings(self) -> Dict[str, Any]:
        """
        Load application settings.

        Returns:
            Settings dictionary with defaults if not found.
        """
        default_settings = {
            "startup_mode": "last_used",  # Options: "last_used" or "default_template"
            "default_template": None
        }

        try:
            if not self.settings_file.exists():
                return default_settings

            with open(self.settings_file, 'r', encoding='utf-8') as f:
                settings = json.load(f)
                # Merge with defaults to ensure all keys exist
                return {**default_settings, **settings}
        except Exception as e:
            print(f"Error loading app settings: {e}")
            return default_settings

    def get_startup_config(self) -> Optional[Dict[str, Any]]:
        """
        Get the configuration to load on startup based on app settings.

        Returns:
            Configuration data dictionary or None.
        """
        settings = self.load_app_settings()
        startup_mode = settings.get("startup_mode", "last_used")

        if startup_mode == "default_template":
            template_name = settings.get("default_template")
            if template_name:
                return self.load_template(template_name)

        # Default to last used config
        return self.load_last_config()
