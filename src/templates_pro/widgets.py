"""The TipTap editor as a Django form widget.

Works in the admin and in your own (non-admin) forms; remember
``{{ form.media }}`` in your page template.

    body = forms.CharField(widget=TemplateEditorWidget(template_type="invoice"))

Options:

``preset``         "full" | "simple" | "minimal" (toolbar richness)
``skin``           "default" | "dark" | "paper" | "compact" (editor look)
``template_type``  fixed type key whose variables the picker offers
``type_field``     name of a form field holding the type key (picker follows it)
``types_field``    name of a multi-select field of type keys (used by blocks)
``height``         editor height in px
``preview``        show the Preview button (needs templates_pro.urls)
``upload``         offer image upload, paste and drop (needs templates_pro.urls and
                   ``UPLOAD_PERMISSION`` not False)
``direction``      "ltr" | "rtl" | "auto" (auto: by the locale)
``direction_field`` name of a form field holding the direction (editor follows it)
``locale_field``   name of a form field holding the locale (used when direction is auto)
``toolbar``        explicit list of toolbar items, overriding the preset
``source``         offer the HTML source mode (``None``: ``EDITOR["source"]``, by default
                   only with the "full" preset). Who gets it is ``SOURCE_PERMISSION``,
                   checked when the widget knows the request: see :func:`bind_request`
                   (the package admin does it for you).
``request``        the current request, for ``SOURCE_PERMISSION`` (or use :func:`bind_request`)

The font list of the ``fontFamily`` toolbar item comes from ``TEMPLATES_PRO["FONTS"]``.
"""

from __future__ import annotations

from django import forms
from django.templatetags.static import static
from django.urls import NoReverseMatch, reverse

from .conf import tp_settings
from .core.compiler import DYNAMIC_VALUES, clean_style
from .core.formatting import CONDITION_OPS, DATE_STYLES, TEXT_CASES
from .core.renderers import font_families

EDITOR_JS = "templates_pro/editor/templates-pro-editor.js"
EDITOR_CSS = "templates_pro/editor/templates-pro-editor.css"
#: The code view of the HTML source mode; the editor loads it the first time it is opened.
SOURCE_JS = "templates_pro/editor/templates-pro-source.js"

COMMON_CURRENCIES = ["USD", "EUR", "GBP", "ILS", "CHF", "JPY", "CAD", "AUD", "SEK", "NOK", "DKK",
                     "PLN", "CZK", "INR", "CNY", "BRL", "MXN", "ZAR"]


def parse_fonts(entries) -> tuple[list[dict[str, str]], list[str]]:
    """Turn ``TEMPLATES_PRO["FONTS"]`` into the editor's font list. Returns (choices, errors).

    An entry is a CSS ``font-family`` value such as ``'Arial, "Noto Sans", sans-serif'`` (its
    first name is the label) or ``{"label": ..., "family": ...}``. A choice is
    ``{"label": ..., "value": ...}``. An entry is refused when the sanitiser would not store
    its value, or when one of its names is not a plain font name that PDF and DOCX can use.
    """
    choices, errors = [], []
    if isinstance(entries, (str, bytes, dict)):  # a lone value: its characters are not fonts
        return choices, [f"{entries!r} must be a list of font-family values"]
    for entry in entries or []:
        is_dict = isinstance(entry, dict)
        family = " ".join(str((entry.get("family") if is_dict else entry) or "").split())
        names = font_families(family)
        parts = [part for part in family.split(",") if part.strip()]
        if (not names or len(names) != len(parts)
                or clean_style(f"font-family: {family}") != f"font-family: {family}"):
            errors.append(f"{entry!r} is not a usable font-family value")
            continue
        label = str(entry.get("label") or "") if is_dict else ""
        choices.append({"label": label or names[0], "value": family})
    return choices, errors


def font_choices() -> list[dict[str, str]]:
    """The fonts the editor offers; unusable entries are left out (``manage.py check`` names them)."""
    return parse_fonts(tp_settings.FONTS)[0]


def source_allowed(*, source=None, preset=None, request=None) -> bool:
    """Whether the editor offers the HTML source mode.

    ``source`` (the widget option) wins over ``EDITOR["source"]``; when both are ``None``,
    only the "full" preset has it. ``SOURCE_PERMISSION = False`` turns it off everywhere.
    With a ``request``, its user must pass ``SOURCE_PERMISSION``; without one, the
    setting alone decides (the sanitiser runs on every save either way).
    """
    from .uploads import check_permission

    rule = tp_settings.SOURCE_PERMISSION
    if rule is False:
        return False
    defaults = tp_settings.EDITOR
    if source is None:
        source = defaults.get("source")
    if source is None:
        source = (preset or defaults.get("preset", "full")) == "full"
    if not source:
        return False
    return request is None or check_permission(rule, request)


def bind_request(form, request) -> None:
    """Give every :class:`TemplateEditorWidget` of ``form`` (an instance) the request.

    The widget then offers the HTML source mode only to users who pass
    ``SOURCE_PERMISSION``. Call it in your view after creating the form.
    """
    for field in form.fields.values():
        if isinstance(field.widget, TemplateEditorWidget):
            field.widget.request = request


def editor_config(*, preset=None, skin=None, template_type=None, type_field=None,
                  types_field=None, height=None, preview=True, toolbar=None,
                  placeholder="", direction=None, direction_field=None, locale_field=None,
                  upload=True, source=None, request=None) -> dict:
    """Build the JSON config the editor bundle reads (also usable from your own JS pages)."""
    from .models import SiteConstant, TemplateBlock
    from .registry import all_types
    from .themes import theme_choices

    defaults = tp_settings.EDITOR
    preview_url = None
    if preview:
        try:
            preview_url = reverse("templates_pro:preview")
        except NoReverseMatch:
            preview_url = None
    from .uploads import IMAGE_TYPES, uploads_enabled

    upload_url = None
    if upload and uploads_enabled():
        try:
            upload_url = reverse("templates_pro:upload_image")
        except NoReverseMatch:
            upload_url = None
    blocks = [
        {"slug": b.slug, "name": b.name, "category": b.category,
         "types": b.template_types or [], "html": b.body}
        for b in TemplateBlock.objects.filter(is_active=True).only(
            "slug", "name", "category", "template_types", "body")
    ]
    constants = [
        {"key": c.key, "label": c.label, "value": c.value}
        for c in SiteConstant.objects.filter(is_active=True).only("key", "label", "value")
    ]
    from .core.formatting import RTL_LANGUAGES
    from .services import get_constants

    db_keys = {c["key"] for c in constants}
    for key, value in get_constants().items():
        if key not in db_keys:
            constants.append({"key": key, "label": key.replace("_", " ").title(),
                              "value": str(value)})
    return {
        "preset": preset or defaults.get("preset", "full"),
        "skin": skin or defaults.get("skin", "default"),
        "height": height or defaults.get("height", 460),
        "toolbar": toolbar,
        "source": source_allowed(source=source, preset=preset, request=request),
        "sourceViewUrl": static(SOURCE_JS),
        "placeholder": str(placeholder or ""),
        "templateType": template_type,
        "direction": direction or "auto",
        "directionField": direction_field,
        "localeField": locale_field,
        "rtlLanguages": sorted(RTL_LANGUAGES),
        "typeField": type_field,
        "typesField": types_field,
        "previewUrl": preview_url,
        "uploadUrl": upload_url,
        "imageMaxSize": tp_settings.IMAGE_MAX_SIZE,
        "imageTypes": sorted(set(IMAGE_TYPES.values())),
        "outputFormats": list(tp_settings.OUTPUT_FORMATS),
        "types": [t.to_json() for t in all_types()],
        "blocks": blocks,
        "constants": constants,
        "dynamic": [{"key": k, "label": str(v["label"]), "type": v["type"]}
                    for k, v in DYNAMIC_VALUES.items()],
        "themes": [{"key": k, "label": label} for k, label in theme_choices()],
        "fonts": font_choices(),
        "formats": {
            "dateStyles": list(DATE_STYLES),
            "textCases": list(TEXT_CASES),
            "conditionOps": list(CONDITION_OPS),
            "currencies": COMMON_CURRENCIES,
            "defaultCurrency": tp_settings.DEFAULT_CURRENCY,
            "locale": tp_settings.locale,
        },
    }


class TemplateEditorWidget(forms.Textarea):
    template_name = "templates_pro/widgets/editor.html"

    def __init__(self, attrs=None, *, preset=None, skin=None, template_type=None, type_field=None,
                 types_field=None, height=None, preview=True, toolbar=None, placeholder="",
                 direction=None, direction_field=None, locale_field=None, upload=True,
                 source=None, request=None):
        super().__init__(attrs)
        self.options = dict(preset=preset, skin=skin, template_type=template_type,
                            type_field=type_field, types_field=types_field, height=height,
                            preview=preview, toolbar=toolbar, placeholder=placeholder,
                            direction=direction, direction_field=direction_field,
                            locale_field=locale_field, upload=upload, source=source)
        self.request = request

    class Media:
        js = [EDITOR_JS]
        css = {"all": [EDITOR_CSS]}

    def get_context(self, name, value, attrs):
        context = super().get_context(name, value, attrs)
        widget_id = context["widget"]["attrs"].get("id") or f"id_{name}"
        context["widget"]["tp_config_id"] = f"{widget_id}_tpconfig"
        context["widget"]["tp_config"] = editor_config(**self.options, request=self.request)
        return context
