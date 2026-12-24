"""System checks: run with ``manage.py check``."""

from django.core.checks import Error, Tags, Warning, register

from .conf import tp_settings


@register(Tags.compatibility)
def check_templates_pro(app_configs=None, **kwargs):
    from .core.renderers import all_renderers
    from .registry import all_types
    from .themes import all_themes, theme_exists
    from .widgets import parse_fonts

    messages = []
    renderers = all_renderers()
    for fmt in tp_settings.OUTPUT_FORMATS:
        renderer = renderers.get(fmt)
        if renderer is None:
            messages.append(Error(
                f"TEMPLATES_PRO['OUTPUT_FORMATS'] contains {fmt!r} but no renderer is registered.",
                id="templates_pro.E001"))
        elif not renderer.is_available():
            if fmt == "pdf" and getattr(renderer, "engine", "") == "weasyprint":
                hint = ("WeasyPrint needs its Pango system library (see docs/installation.md), or "
                        "remove PDF_ENGINE to use the default Typst engine (no system libraries).")
            elif fmt == "pdf":
                hint = "pip install typst"
            else:
                hint = f"pip install python-docx, or remove {fmt!r} from TEMPLATES_PRO['OUTPUT_FORMATS']."
            messages.append(Warning(
                f"Output format {fmt!r} is enabled but its library is not available.",
                hint=hint, id="templates_pro.W001"))
    for fmt in tp_settings.DEFAULT_OUTPUT_FORMATS:
        if fmt not in tp_settings.OUTPUT_FORMATS:
            messages.append(Error(
                f"DEFAULT_OUTPUT_FORMATS contains {fmt!r}, which is not in OUTPUT_FORMATS.",
                id="templates_pro.E002"))
    for key in all_themes():
        if not theme_exists(key):
            messages.append(Error(f"Theme {key!r}: CSS file not found.", id="templates_pro.E003"))
    if tp_settings.DEFAULT_THEME not in all_themes():
        messages.append(Error(f"DEFAULT_THEME {tp_settings.DEFAULT_THEME!r} is not a known theme.",
                              id="templates_pro.E004"))
    for problem in parse_fonts(tp_settings.FONTS)[1]:
        messages.append(Error(
            f"TEMPLATES_PRO['FONTS']: {problem}.",
            hint=("Use a CSS font-family value of plain font names, for example "
                  "'Arial, \"Noto Sans\", sans-serif', or {'label': ..., 'family': ...}."),
            id="templates_pro.E005"))
    for name, off, code in (("UPLOAD_PERMISSION", "uploads off", "E006"),
                            ("SOURCE_PERMISSION", "source mode off", "E008")):
        rule = getattr(tp_settings, name)
        if not (rule is None or rule is False or callable(rule)
                or (isinstance(rule, str) and rule.count(".") == 1)):
            messages.append(Error(
                f"TEMPLATES_PRO[{name!r}] = {rule!r} is not a valid value.",
                hint=("Use a permission such as 'templates_pro.change_documenttemplate', None "
                      f"(any logged-in user), a callable(request) -> bool, or False ({off})."),
                id=f"templates_pro.{code}"))
    size = tp_settings.IMAGE_MAX_SIZE
    if isinstance(size, bool) or not isinstance(size, int) or size <= 0:
        messages.append(Error(
            f"TEMPLATES_PRO['IMAGE_MAX_SIZE'] = {size!r} must be a positive number of bytes.",
            id="templates_pro.E007"))
    if not all_types():
        messages.append(Warning(
            "No document template types are registered.",
            hint="Create a doctemplate_types.py module in one of your apps; see docs/quickstart.md.",
            id="templates_pro.W002"))
    return messages
