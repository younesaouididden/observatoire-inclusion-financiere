from sources.bkam_localites import _period_from_text


def test_monthly_title():
    assert _period_from_text("Répartition par localités, des guichets, des dépôts et des crédits 12-2025") == "2025-12"


def test_annual_title():
    assert _period_from_text("Ventilation par localités des comptes de dépôt de l'ensemble des banques - A fin décembre 2024") == "2024-12"


def test_no_period():
    assert _period_from_text("Télécharger") is None


def test_safe_url_encodes_spaces_and_accents():
    from sources.base import safe_url
    u = safe_url("https://www.bkam.ma/content/download/537600/5662959/Par localités à fin Décembre 2016.pdf")
    assert " " not in u and "é" not in u
    assert u.endswith("Par%20localit%C3%A9s%20%C3%A0%20fin%20D%C3%A9cembre%202016.pdf")


def test_safe_url_keeps_encoded():
    from sources.base import safe_url
    u = "https://www.bkam.ma/content/download/1/2/R%C3%A9partition%2012%202025.pdf"
    assert safe_url(u) == u
