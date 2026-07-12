"""Load localized prompt templates and substitute runtime variables."""

import os

class TemplateParser:
    """Find prompt groups under ``locales/<language>`` with fallback support."""

    def __init__(self, language: str=None, default_language='en'):
        """Store locale paths and select the first usable language."""
        # Resolve from this file, not the shell's current working directory.
        self.current_path = os.path.dirname(os.path.abspath(__file__))
        self.default_language = default_language
        self.language = None

        self.set_language(language)

    
    def set_language(self, language: str):
        """Select ``language`` when its directory exists, else the default."""
        if not language:
            self.language = self.default_language

        # Merely having a locale directory marks the language as available.
        language_path = os.path.join(self.current_path, "locales", language)
        if os.path.exists(language_path):
            self.language = language
        else:
            self.language = self.default_language

    def get(self, group: str, key: str, vars: dict={}):
        """Render one ``string.Template`` from a locale module.

        ``group`` is a module name such as ``rag`` and ``key`` is a variable in
        that module such as ``system_prompt``. Missing group files return
        ``None``; a missing key raises ``AttributeError`` through ``getattr``.
        """
        if not group or not key:
            return None
        
        # Try the selected language first, then repeat with the fallback.
        group_path = os.path.join(self.current_path, "locales", self.language, f"{group}.py" )
        targeted_language = self.language
        if not os.path.exists(group_path):
            group_path = os.path.join(self.current_path, "locales", self.default_language, f"{group}.py" )
            targeted_language = self.default_language

        if not os.path.exists(group_path):
            return None
        
        # Import only after the path check. ``fromlist`` makes __import__ return
        # the leaf locale module instead of the top-level ``stores`` package.
        module = __import__(f"stores.llm.templates.locales.{targeted_language}.{group}", fromlist=[group])

        if not module:
            return None
        
        # ``string.Template.substitute`` replaces placeholders like $query and
        # raises KeyError if a required value is missing.
        key_attribute = getattr(module, key)
        return key_attribute.substitute(vars)
