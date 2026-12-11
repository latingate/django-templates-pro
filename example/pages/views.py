from types import SimpleNamespace

from django.core.exceptions import ValidationError
from django.http import Http404
from django.shortcuts import redirect, render
from django.urls import reverse

from templates_pro.conf import tp_settings
from templates_pro.core.compiler import compile_html
from templates_pro.core.engine import TemplateRenderError
from templates_pro.core.formatting import direction_for
from templates_pro.core.renderers import BASE_CSS
from templates_pro.services import render_body
from templates_pro.themes import theme_css

from .forms import PageForm
from .storage import load_page, save_page


def page_edit(request):
    """The form: page_slug + editor. Saving writes <PAGES_DIR>/<page_slug>.pag."""
    if request.method == "POST":
        form = PageForm(request.POST)
        if form.is_valid():
            slug = form.cleaned_data["page_slug"]
            save_page(slug, form.cleaned_data["body"])
            return redirect(f"{reverse('page_view')}?page_slug={slug}")
    else:
        # /pages/edit/?page_slug=about opens an existing page for editing.
        slug = request.GET.get("page_slug", "")
        try:
            body = load_page(slug) if slug else None
        except ValidationError:
            slug, body = "", None
        form = PageForm(initial={"page_slug": slug, "body": body or ""})
    return render(request, "pages/page_edit.html", {"form": form})


def page_view(request):
    """/pages/view/?page_slug=about shows the page stored in about.pag."""
    slug = request.GET.get("page_slug", "")
    try:
        body = load_page(slug)
    except ValidationError:
        body = None
    if body is None:
        raise Http404("No such page")
    # The file is compiled again on every view, so a hand-edited file is cleaned too.
    result = compile_html(body, schema={})
    if result.errors:
        raise Http404("This page cannot be shown")
    locale = tp_settings.locale
    page = SimpleNamespace(compiled=result.source, header_block=None, footer_block=None)
    try:
        content, _header, _footer = render_body(page, {}, locale=locale, request=request)
    except TemplateRenderError:
        raise Http404("This page cannot be shown") from None
    return render(request, "pages/page_view.html", {
        "page_slug": slug,
        "content": content,
        "css": BASE_CSS + theme_css(tp_settings.DEFAULT_THEME),
        "lang": locale.split("_")[0].lower(),
        "direction": direction_for(locale),
    })
