import pytest

from sayqal.kirish import imlo_belgilarini_tekisla


@pytest.mark.parametrize(
    ("matn", "kutilgan"),
    [
        ("o'zbek", "oʻzbek"),
        ("g'oya", "gʻoya"),
        ("ma'no", "maʼno"),
        ("O'Bauer", "OʼBauer"),
        ("O'Brayen", "OʼBrayen"),
        ("D'Artanyan", "DʼArtanyan"),
        ("apostrofsiz matn", "apostrofsiz matn"),
    ],
)
def test_imlo_belgilarini_tekisla(matn, kutilgan):
    assert imlo_belgilarini_tekisla(matn) == kutilgan
