"""Public landing metadata. Never include a board or its query parameters."""

from pathlib import Path

from fastapi import APIRouter
from fastapi.responses import HTMLResponse, PlainTextResponse, Response

from ..core.config import get_settings

router = APIRouter()
ROOT = "https://otkrytka.agentspore.com/"
PAGES = {"ru": ROOT, "en": ROOT + "?lang=en"}


@router.get("/robots.txt", include_in_schema=False)
def robots() -> PlainTextResponse:
    return PlainTextResponse(f"User-agent: *\nAllow: /\nSitemap: {ROOT}sitemap.xml\n")


@router.get("/sitemap.xml", include_in_schema=False)
def sitemap() -> Response:
    urls = "".join(f"<url><loc>{url}</loc></url>" for url in PAGES.values())
    return Response(
        f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>',
        media_type="application/xml",
    )


@router.api_route("/", methods=["GET", "HEAD"], include_in_schema=False)
def home(lang: str = "ru") -> HTMLResponse:
    path = Path(get_settings().frontend_dir) / "index.html"
    html = path.read_text(encoding="utf-8")
    heading = "Коллективная открытка онлайн"
    if lang == "en":
        heading = "Online group greeting card"
        for original, translation in (
            ('<html lang="ru">', '<html lang="en">'),
            (
                "Коллективная открытка онлайн без регистрации — Открытка",
                "Online group greeting card without signup — Otkrytka",
            ),
            (
                "Соберите тёплые слова и фото для того, кто дорог. Одна ссылка, без регистрации.",
                "Share one link to collect messages and photos in a group card. No signup required.",
            ),
            ('content="Открытка"', 'content="Otkrytka"'),
            ("ru_RU", "en_US"),
            (ROOT + '"', PAGES["en"] + '"'),
        ):
            html = html.replace(original, translation)
    verification = '<meta name="yandex-verification" content="43990bc000d5a737">'
    alternatives = "".join(
        f'<link rel="alternate" hreflang="{code}" href="{url}">'
        for code, url in (PAGES | {"x-default": ROOT}).items()
    )
    html = html.replace("</head>", verification + alternatives + "</head>").replace(
        '<div id="app"></div>', f'<div id="app"><h1>{heading}</h1></div>'
    )
    return HTMLResponse(html, headers={"Cache-Control": "no-cache"})
