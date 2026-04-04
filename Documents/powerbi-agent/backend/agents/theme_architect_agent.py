
import json
from pydantic import BaseModel
from backend.core.config import settings
class BrandDNA(BaseModel):
    primary_color: str  # Hex
    secondary_color: str  # Hex
    background_color: str = "#F5F5F5"
    font_family: str = "Segoe UI"
    icon_style: str = "fluent" # fluent, line, solid

class ThemeArchitectAgent:
    """
    Expert in Power BI Theme JSON generation.
    Ensures WCAG AA compliance (4.5:1 contrast) and Brand DNA alignment.
    Recommendation #7: Semantic Iconography.
    """

    def generate_theme_json(self, dna: BrandDNA) -> dict:
        """
        Generates a Power BI Theme JSON with auto-contrast correction and icons.
        """
        # Recommendation #2: Auto-Contrast Correction
        text_color = "#252423" # Dark Charcoal default
        if not self._is_contrast_safe(dna.background_color, text_color):
            text_color = "#FFFFFF" # Switch to white if background is too dark

        # Audit data colors for visibility
        primary = dna.primary_color
        if not self._is_contrast_safe(dna.background_color, primary):
            # Shift to a darker/lighter version of the hue if possible (simplified for now)
            primary = "#000000" if self._get_luminance(dna.background_color) > 0.5 else "#FFFFFF"

        # Recommendation #7: Icon Mapping
        icons = {
            "sales": "https://api.iconify.design/fluent:cart-24-regular.svg",
            "hr": "https://api.iconify.design/fluent:people-24-regular.svg",
            "finance": "https://api.iconify.design/fluent:money-24-regular.svg",
            "it": "https://api.iconify.design/fluent:desktop-24-regular.svg"
        }

        theme = {
            "name": f"Generated_{dna.primary_color}",
            "icons": icons,
            "dataColors": [
                primary,
                dna.secondary_color,
                "#333333", "#666666", "#999999", "#CCCCCC"
            ],
            "background": dna.background_color,
            "foreground": text_color,
            "tableAccent": primary,
            "visualStyles": {
                "*": {
                    "*": {
                        "*": [
                            {
                                "fontSize": 10,
                                "fontFamily": dna.font_family,
                                "color": {"solid": {"color": text_color}}
                            }
                        ],
                        "title": [
                            {
                                "show": True,
                                "fontFamily": dna.font_family,
                                "fontSize": 12,
                                "color": {"solid": {"color": primary}}
                            }
                        ]
                    }
                }
            }
        }
        return theme

    def _get_luminance(self, hex_color: str) -> float:
        """Calculates relative luminance of a hex color."""
        hex_color = hex_color.lstrip('#')
        rgb = [int(hex_color[i:i+2], 16) / 255.0 for i in (0, 2, 4)]
        # Formula for relative luminance: 0.2126*R + 0.7152*G + 0.0722*B
        return 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2]

    def _is_contrast_safe(self, bg: str, fg: str) -> bool:
        """Rough WCAG AA 4.5:1 check based on luminance difference."""
        l1 = self._get_luminance(bg)
        l2 = self._get_luminance(fg)
        ratio = (max(l1, l2) + 0.05) / (min(l1, l2) + 0.05)
        return ratio >= 4.5

    def persist_theme(self, theme: dict, report_name: str) -> str:
        """Saves the theme to the outputs directory."""
        filename = f"theme_{report_name}.json"
        path = settings.output_dir / filename
        with open(path, "w") as f:
            json.dump(theme, f, indent=2)
        return str(path)
