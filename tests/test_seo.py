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
