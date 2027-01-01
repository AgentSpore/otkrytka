from xml.etree import ElementTree

import pytest


@pytest.mark.asyncio
async def test_public_languages(client):
    root = "https://otkrytka.agentspore.com/"
    robots = await client.get("/robots.txt")
    assert "Sitemap: " + root + "sitemap.xml" in robots.text
    sitemap = ElementTree.fromstring((await client.get("/sitemap.xml")).content)
    assert [n.text for n in sitemap.findall("./{*}url/{*}loc")] == [
        root,
        root + "?lang=en",
    ]
    for lang, suffix in (("ru", ""), ("en", "?lang=en")):
        html = (await client.get("/" + suffix)).text
        assert f'<html lang="{lang}">' in html
        assert f'rel="canonical" href="{root}{suffix}"' in html
        assert html.count("hreflang=") == 3
        assert "<h1>" in html
    for private in [
        "/health",
        "/api/v1/boards",
        "/docs",
        "/random",
        "/c/missing",
        "/embed/missing",
    ]:
        assert "noindex" in (await client.get(private)).headers.get("x-robots-tag", "")


@pytest.mark.asyncio
async def test_verification_and_critical_path(client):
    for suffix in ("", "?lang=en"):
        html = (await client.get("/" + suffix)).text
        head = html.partition("</head>")[0]
        marker = 'name="yandex-verification" content="'
        assert head.count(marker) == 1
        value = head.partition(marker)[2].partition('"')[0]
        assert len(value) == 16 and value.isalnum()
        assert "https://cdn.tailwindcss.com" not in html
        assert '<script src="/vendor/' not in html.partition('<div id="app">')[0]
        assert "<h1>" in html and "hero-reveal-1" not in html
