from types import SimpleNamespace

from django.conf import settings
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
from .storage import is_slug, list_pages, load_page, save_page


def tutorial_url() -> str:
    """Target of the optional "Tutorial" link on both pages (the demo project sets it)."""
    return str(getattr(settings, "PAGES_TUTORIAL_URL", ""))


def page_edit(request):
    """The form: the list of stored pages, page_slug and the editor.

    Saving writes <PAGES_DIR>/<page_slug>.dtp. With the slug of the page that was opened
    it replaces that file; with a new slug it creates a new file.
    """
    if request.method == "POST":
        form = PageForm(request.POST)
        if form.is_valid():
            slug = form.cleaned_data["page_slug"]
            save_page(slug, form.cleaned_data["body"])
            return redirect(f"{reverse('page_view')}?page_slug={slug}")
    else:
        # /pages/edit/?page_slug=about opens about.dtp. The list of pages sends this.
        slug = request.GET.get("page_slug", "")
        form = PageForm(initial={"page_slug": slug if is_slug(slug) else "",
                                 "body": load_page(slug) or ""})
    return render(request, "pages/page_edit.html", {
        "form": form,
        "pages": list_pages(),
        "current": form["page_slug"].value() or "",
        "tutorial_url": tutorial_url(),
    })


def page_view(request):
    """/pages/view/?page_slug=about shows the page stored in about.dtp."""
    slug = request.GET.get("page_slug", "")
    body = load_page(slug)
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
        "tutorial_url": tutorial_url(),
    })
