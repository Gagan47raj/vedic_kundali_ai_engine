"""Classical mapping tables for Ashtakoota.

Source: B.V. Raman, "Hindu Predictive Astrology" (1982);
M. Ramakrishna Bhat, "Essentials of Horary Astrology" (1985);
and standard Ashtakoota tables from classical texts.
"""

# Varna: Brahmin (1), Kshatriya (2), Vaishya (3), Shudra (4)
# Mapping from Moon sign to Varna.
# Aries, Leo, Sagittarius = Kshatriya (2)
# Taurus, Virgo, Capricorn = Vaishya (3)
# Gemini, Libra, Aquarius = Shudra (4)
# Cancer, Scorpio, Pisces = Brahmin (1)
MOON_SIGN_VARNA: tuple[int, ...] = (
    2, 3, 4, 1, 2, 3, 4, 1, 2, 3, 4, 1,
)


# Vashya: sign groups for mutual control.
# 5 = human, 4 = quadruped, 3 = jalachara, 2 = vanachara, 1 = keeta.
VASHYA_GROUP: tuple[int, ...] = (
    4, 4, 5, 3, 2, 5, 5, 1, 5, 4, 5, 3,
)


# Yoni: animal symbols for each nakshatra (0-26).
# 0=Horse, 1=Elephant, 2=Sheep, 3=Serpent, 4=Serpent, 5=Dog,
# 6=Cat, 7=Sheep, 8=Cat, 9=Rat, 10=Rat, 11=Cow, 12=Buffalo,
# 13=Tiger, 14=Buffalo, 15=Tiger, 16=Deer, 17=Deer, 18=Dog,
# 19=Monkey, 20=Monkey, 21=Mongoose, 22=Lion, 23=Horse,
# 24=Lion, 25=Serpent, 26=Elephant.
NAKSHATRA_YONI: tuple[int, ...] = (
    0,   # Ashwini - Horse
    1,   # Bharani - Elephant
    2,   # Krittika - Sheep
    3,   # Rohini - Serpent
    3,   # Mrigashira - Serpent
    5,   # Ardra - Dog
    6,   # Punarvasu - Cat
    7,   # Pushya - Sheep
    8,   # Ashlesha - Cat
    9,   # Magha - Rat
    10,  # Purva Phalguni - Rat
    11,  # Uttara Phalguni - Cow
    12,  # Hasta - Buffalo
    13,  # Chitra - Tiger
    14,  # Swati - Buffalo
    15,  # Vishakha - Tiger
    16,  # Anuradha - Deer
    17,  # Jyeshtha - Deer
    18,  # Mula - Dog
    19,  # Purva Ashadha - Monkey
    20,  # Uttara Ashadha - Mongoose
    21,  # Shravana - Monkey
    22,  # Dhanishta - Lion
    23,  # Shatabhisha - Horse
    24,  # Purva Bhadrapada - Lion
    25,  # Uttara Bhadrapada - Cow
    26,  # Revati - Elephant
)

# Yoni enemy pairs: (yin_yang_id, max 4 points)
# Enemy pairs: Horse-Buffalo, Elephant-Lion, Sheep-Monkey,
# Serpent-Mongoose, Dog-Deer, Cat-Rat, Cow-Tiger.
YONI_ENEMIES: dict[int, int] = {
    0: 12,   # Horse vs Buffalo
    1: 22,   # Elephant vs Lion
    2: 19,   # Sheep vs Monkey
    3: 20,   # Serpent vs Mongoose
    5: 16,   # Dog vs Deer
    6: 9,    # Cat vs Rat
    11: 13,  # Cow vs Tiger
}

# Gana: Deva (1), Manushya (2), Rakshasa (3)
# Mapping from nakshatra index to Gana.
NAKSHATRA_GANA: tuple[int, ...] = (
    1, 2, 3, 2, 1, 2, 1, 1, 3, 3, 2, 2, 1, 1, 3, 3, 2, 2, 3, 3, 2, 1, 3, 3, 2, 1, 1,
)

# Nadi: Adi (1), Madhya (2), Antya (3)
# Mapping from nakshatra index to Nadi.
NAKSHATRA_NADI: tuple[int, ...] = (
    1, 2, 3, 3, 2, 1, 1, 2, 3, 3, 2, 1, 1, 2, 3, 3, 2, 1, 1, 2, 3, 3, 2, 1, 1, 2, 3,
)

# Tara: based on the count from one nakshatra to another, mod 9.
# 0 = Janma, 1 = Sampat, 2 = Vipat, 3 = Kshema, 4 = Pratyari,
# 5 = Sadhaka, 6 = Vadha, 7 = Mitra, 8 = Atimitra.
TARA_NAMES: tuple[str, ...] = (
    "Janma", "Sampat", "Vipat", "Kshema", "Pratyari",
    "Sadhaka", "Vadha", "Mitra", "Atimitra",
)