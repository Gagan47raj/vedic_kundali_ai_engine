"""Ashtakoota (eight-factor) compatibility scoring.

Each factor returns points 0 to max. The total is out of 36.
"""

from app.domain.ephemeris.types import Graha
from app.domain.veda.compatibility.constants import (
    MOON_SIGN_VARNA,
    NAKSHATRA_GANA,
    NAKSHATRA_NADI,
    NAKSHATRA_YONI,
    TARA_NAMES,
    VASHYA_GROUP,
    YONI_ENEMIES,
)
from app.domain.veda.compatibility.types import (
    AshtakootaResult,
    CompatibilityProfile,
)
from app.domain.veda.sign import SIGN_LORDS


# Natural friendship between planets (for Graha Maitri)
FRIENDSHIP: dict[str, dict[str, str]] = {
    "Sun": {
        "Moon": "friend", "Mars": "friend", "Jupiter": "friend",
        "Mercury": "neutral", "Venus": "enemy", "Saturn": "enemy",
    },
    "Moon": {
        "Sun": "friend", "Mercury": "friend", "Mars": "neutral",
        "Jupiter": "neutral", "Venus": "neutral", "Saturn": "neutral",
    },
    "Mars": {
        "Sun": "friend", "Moon": "friend", "Jupiter": "friend",
        "Venus": "neutral", "Mercury": "enemy", "Saturn": "enemy",
    },
    "Mercury": {
        "Sun": "friend", "Venus": "friend", "Mars": "neutral",
        "Jupiter": "neutral", "Moon": "enemy", "Saturn": "neutral",
    },
    "Jupiter": {
        "Sun": "friend", "Moon": "friend", "Mars": "friend",
        "Saturn": "neutral", "Mercury": "enemy", "Venus": "enemy",
    },
    "Venus": {
        "Mercury": "friend", "Saturn": "friend", "Mars": "neutral",
        "Jupiter": "neutral", "Sun": "enemy", "Moon": "enemy",
    },
    "Saturn": {
        "Mercury": "friend", "Venus": "friend", "Jupiter": "neutral",
        "Sun": "enemy", "Moon": "enemy", "Mars": "enemy",
    },
}


def _varna_points(bride: CompatibilityProfile, groom: CompatibilityProfile) -> int:
    """Varna: 1 point if groom's Varna >= bride's Varna, else 0."""
    bride_varna = MOON_SIGN_VARNA[bride.moon_sign_index]
    groom_varna = MOON_SIGN_VARNA[groom.moon_sign_index]
    return 1 if groom_varna >= bride_varna else 0


def _vashya_points(bride: CompatibilityProfile, groom: CompatibilityProfile) -> int:
    """Vashya: 2 points if same group, 1 if one controls the other, 0 otherwise.

    Simplified: same group = 2, adjacent groups = 1, enemy groups = 0.
    """
    bride_group = VASHYA_GROUP[bride.moon_sign_index]
    groom_group = VASHYA_GROUP[groom.moon_sign_index]
    if bride_group == groom_group:
        return 2
    # Adjacent groups (difference of 1) get 1 point
    if abs(bride_group - groom_group) == 1:
        return 1
    return 0


def _tara_points(bride: CompatibilityProfile, groom: CompatibilityProfile) -> int:
    """Tara: based on nakshatra count between bride and groom.

    Count from bride's nakshatra to groom's, mod 9.
    Even Tara (Sampat, Kshema, Sadhaka, Mitra, Atimitra) = 1.5 points each.
    Odd Tara (Janma, Vipat, Pratyari, Vadha) = 0 points.
    Total rounded to 0-3.
    """
    count = (groom.moon_nakshatra_index - bride.moon_nakshatra_index) % 27
    tara_index = count % 9
    tara_name = TARA_NAMES[tara_index]
    if tara_name in ("Janma", "Vipat", "Pratyari", "Vadha"):
        return 0
    return 3  # Simplified: any benefic Tara gives full 3 points


def _yoni_points(bride: CompatibilityProfile, groom: CompatibilityProfile) -> int:
    """Yoni: 4 points if same animal, 0 if enemy, 1-3 for other pairs.

    Simplified: same = 4, enemy = 0, otherwise = 2.
    """
    bride_yoni = NAKSHATRA_YONI[bride.moon_nakshatra_index]
    groom_yoni = NAKSHATRA_YONI[groom.moon_nakshatra_index]

    if bride_yoni == groom_yoni:
        return 4
    if YONI_ENEMIES.get(bride_yoni) == groom_yoni:
        return 0
    if YONI_ENEMIES.get(groom_yoni) == bride_yoni:
        return 0
    return 2  # Simplified: neutral pair


def _graha_maitri_points(
    bride: CompatibilityProfile, groom: CompatibilityProfile
) -> int:
    """Graha Maitri: 5 points based on Moon sign lords' friendship.

    Simplified: friend = 5, neutral = 2, enemy = 0.
    """
    bride_lord = bride.moon_sign_lord
    groom_lord = groom.moon_sign_lord

    if bride_lord == groom_lord:
        return 5  # Same lord

    friendship = FRIENDSHIP.get(bride_lord, {}).get(groom_lord, "neutral")
    if friendship == "friend":
        return 5
    if friendship == "neutral":
        return 2
    return 0  # enemy


def _gana_points(bride: CompatibilityProfile, groom: CompatibilityProfile) -> int:
    """Gana: 6 points based on nakshatra Gana.

    Deva-Deva = 6, Deva-Manushya = 5, Deva-Rakshasa = 0,
    Manushya-Manushya = 6, Manushya-Rakshasa = 0,
    Rakshasa-Rakshasa = 6.
    """
    bride_gana = NAKSHATRA_GANA[bride.moon_nakshatra_index]
    groom_gana = NAKSHATRA_GANA[groom.moon_nakshatra_index]

    if bride_gana == groom_gana:
        return 6
    if (bride_gana == 1 and groom_gana == 2) or (bride_gana == 2 and groom_gana == 1):
        return 5
    return 0


def _bhakoot_points(bride: CompatibilityProfile, groom: CompatibilityProfile) -> int:
    """Bhakoot: 7 points based on Moon sign distance.

    If the distance is 1/7, 2/12, 3/11, 4/10, 5/9, or 6/8, the
    relationship is considered unfavorable for some pairs.
    Simplified: 6/8 and 2/12 and 5/9 are "bad" (0 points);
    others get 7.
    """
    diff = (groom.moon_sign_index - bride.moon_sign_index) % 12
    if diff in (5, 7):  # 6/8
        return 0
    if diff in (1, 11):  # 2/12
        return 0
    if diff in (4, 8):  # 5/9
        return 0
    return 7  # All other pairs get full points


def _nadi_points(bride: CompatibilityProfile, groom: CompatibilityProfile) -> int:
    """Nadi: 8 points if bride and groom have different Nadi types."""
    bride_nadi = NAKSHATRA_NADI[bride.moon_nakshatra_index]
    groom_nadi = NAKSHATRA_NADI[groom.moon_nakshatra_index]
    return 0 if bride_nadi == groom_nadi else 8


def compute_ashtakoota(
    bride: CompatibilityProfile,
    groom: CompatibilityProfile,
) -> AshtakootaResult:
    """Compute Ashtakoota for a pair.

    Args:
        bride: the bride's compatibility profile.
        groom: the groom's compatibility profile.

    Returns:
        AshtakootaResult with eight factors and total.
    """
    varna = _varna_points(bride, groom)
    vashya = _vashya_points(bride, groom)
    tara = _tara_points(bride, groom)
    yoni = _yoni_points(bride, groom)
    graha_maitri = _graha_maitri_points(bride, groom)
    gana = _gana_points(bride, groom)
    bhakoot = _bhakoot_points(bride, groom)
    nadi = _nadi_points(bride, groom)

    total = varna + vashya + tara + yoni + graha_maitri + gana + bhakoot + nadi

    return AshtakootaResult(
        varna=varna,
        vashya=vashya,
        tara=tara,
        yoni=yoni,
        graha_maitri=graha_maitri,
        gana=gana,
        bhakoot=bhakoot,
        nadi=nadi,
        total=total,
    )