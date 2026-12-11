from templates_pro import TemplateType, register


@register
class PageType(TemplateType):
    """Free-text pages: no variables, so the editor's picker offers no fields."""

    key = "page"
    label = "Page"
    schema = {}
