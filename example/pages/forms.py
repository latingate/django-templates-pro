from django import forms
from django.core.exceptions import ValidationError

from templates_pro.core.compiler import compile_html, sanitize_html
from templates_pro.models import TemplateBlock
from templates_pro.registry import get_type
from templates_pro.services import get_constants
from templates_pro.widgets import TemplateEditorWidget

PAGE_TOOLBAR = [
    "undo", "redo", "|", "blockType", "fontFamily", "fontSize", "|",
    "bold", "italic", "underline", "strike", "color", "highlight", "clear", "|",
    "alignLeft", "alignCenter", "alignRight", "alignJustify", "textDirection", "|",
    "bulletList", "orderedList", "blockquote", "hr", "|", "link", "image", "table", "|",
    "constant", "dynamic", "block", ">", "fullscreen",
]


class PageForm(forms.Form):
    page_slug = forms.SlugField(max_length=80, label="Page slug")
    body = forms.CharField(label="Content", widget=TemplateEditorWidget(
        template_type="page", toolbar=PAGE_TOOLBAR, preview=False, height=480,
        placeholder="Write the page…"))

    def clean_body(self):
        body = sanitize_html(self.cleaned_data["body"])
        result = compile_html(
            body, schema=get_type("page").schema, constants=set(get_constants()),
            blocks=set(TemplateBlock.objects.values_list("slug", flat=True)))
        if result.errors:
            raise ValidationError(result.errors)
        return body
