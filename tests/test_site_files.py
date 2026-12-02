"""배포되는 정적 파일 점검: 페이지 머리(index.html)·파비콘·제3자 고지."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"


def test_index_html_is_korean_and_named():
    html = (SITE / "index.html").read_text(encoding="utf-8")
    assert '<html lang="ko">' in html
    title = re.search(r"<title>(.*?)</title>", html).group(1)
    assert "Fuel Hedge Flight Deck" in title
    for name in ('name="description"', 'property="og:title"', 'property="og:description"', 'property="og:type"'):
        assert name in html, name


def test_favicon_is_the_site_icon_not_the_template():
    svg = (SITE / "public" / "favicon.svg").read_text(encoding="utf-8")
    assert "#863bff" not in svg  # Vite 템플릿 보라색
    assert "#5eead4" in svg.lower()  # 사이트 민트


def test_notices_name_every_bundled_package():
    lock = json.loads((SITE / "package-lock.json").read_text(encoding="utf-8"))
    bundled = sorted({k.split("node_modules/")[-1] for k, v in lock["packages"].items()
                      if k and not v.get("dev") and not v.get("devOptional")})
    notices = (ROOT / "THIRD_PARTY_NOTICES.md").read_text(encoding="utf-8")
    missing = [p for p in bundled if p not in notices]
    assert missing == []
