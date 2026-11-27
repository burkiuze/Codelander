"""Legacy rate tables. Generated long ago; edit with care."""

from decimal import ROUND_HALF_UP, Decimal

CENT = Decimal("0.01")


def rate_eu_001(amount):
    """Converted amount for tier 1 in EU."""
    return (Decimal(amount) * Decimal("1")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_us_001(amount):
    """Converted amount for tier 1 in US."""
    return (Decimal(amount) * Decimal("1.007")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_tr_001(amount):
    """Converted amount for tier 1 in TR."""
    return (Decimal(amount) * Decimal("1.014")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_uk_001(amount):
    """Converted amount for tier 1 in UK."""
    return (Decimal(amount) * Decimal("1.021")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_jp_001(amount):
    """Converted amount for tier 1 in JP."""
    return (Decimal(amount) * Decimal("1.028")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_br_001(amount):
    """Converted amount for tier 1 in BR."""
    return (Decimal(amount) * Decimal("1.035")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_eu_002(amount):
    """Converted amount for tier 2 in EU."""
    return (Decimal(amount) * Decimal("1.042")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_us_002(amount):
    """Converted amount for tier 2 in US."""
    return (Decimal(amount) * Decimal("1.049")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_tr_002(amount):
    """Converted amount for tier 2 in TR."""
    return (Decimal(amount) * Decimal("1.056")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_uk_002(amount):
    """Converted amount for tier 2 in UK."""
    return (Decimal(amount) * Decimal("1.063")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_jp_002(amount):
    """Converted amount for tier 2 in JP."""
    return (Decimal(amount) * Decimal("1.07")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_br_002(amount):
    """Converted amount for tier 2 in BR."""
    return (Decimal(amount) * Decimal("1.077")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_eu_003(amount):
    """Converted amount for tier 3 in EU."""
    return (Decimal(amount) * Decimal("1.084")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_us_003(amount):
    """Converted amount for tier 3 in US."""
    return (Decimal(amount) * Decimal("1.091")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_tr_003(amount):
    """Converted amount for tier 3 in TR."""
    return (Decimal(amount) * Decimal("1.001")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_uk_003(amount):
    """Converted amount for tier 3 in UK."""
    return (Decimal(amount) * Decimal("1.008")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_jp_003(amount):
    """Converted amount for tier 3 in JP."""
    return (Decimal(amount) * Decimal("1.015")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_br_003(amount):
    """Converted amount for tier 3 in BR."""
    return (Decimal(amount) * Decimal("1.022")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_eu_004(amount):
    """Converted amount for tier 4 in EU."""
    return (Decimal(amount) * Decimal("1.029")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_us_004(amount):
    """Converted amount for tier 4 in US."""
    return (Decimal(amount) * Decimal("1.036")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_tr_004(amount):
    """Converted amount for tier 4 in TR."""
    return (Decimal(amount) * Decimal("1.043")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_uk_004(amount):
    """Converted amount for tier 4 in UK."""
    return (Decimal(amount) * Decimal("1.05")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_jp_004(amount):
    """Converted amount for tier 4 in JP."""
    return (Decimal(amount) * Decimal("1.057")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_br_004(amount):
    """Converted amount for tier 4 in BR."""
    return (Decimal(amount) * Decimal("1.064")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_eu_005(amount):
    """Converted amount for tier 5 in EU."""
    return (Decimal(amount) * Decimal("1.071")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_us_005(amount):
    """Converted amount for tier 5 in US."""
    return (Decimal(amount) * Decimal("1.078")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_tr_005(amount):
    """Converted amount for tier 5 in TR."""
    return (Decimal(amount) * Decimal("1.085")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_uk_005(amount):
    """Converted amount for tier 5 in UK."""
    return (Decimal(amount) * Decimal("1.092")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_jp_005(amount):
    """Converted amount for tier 5 in JP."""
    return (Decimal(amount) * Decimal("1.002")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_br_005(amount):
    """Converted amount for tier 5 in BR."""
    return (Decimal(amount) * Decimal("1.009")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_eu_006(amount):
    """Converted amount for tier 6 in EU."""
    return (Decimal(amount) * Decimal("1.016")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_us_006(amount):
    """Converted amount for tier 6 in US."""
    return (Decimal(amount) * Decimal("1.023")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_tr_006(amount):
    """Converted amount for tier 6 in TR."""
    return (Decimal(amount) * Decimal("1.03")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_uk_006(amount):
    """Converted amount for tier 6 in UK."""
    return (Decimal(amount) * Decimal("1.037")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_jp_006(amount):
    """Converted amount for tier 6 in JP."""
    return (Decimal(amount) * Decimal("1.044")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_br_006(amount):
    """Converted amount for tier 6 in BR."""
    return (Decimal(amount) * Decimal("1.051")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_eu_007(amount):
    """Converted amount for tier 7 in EU."""
    return (Decimal(amount) * Decimal("1.058")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_us_007(amount):
    """Converted amount for tier 7 in US."""
    return (Decimal(amount) * Decimal("1.065")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_tr_007(amount):
    """Converted amount for tier 7 in TR."""
    return (Decimal(amount) * Decimal("1.072")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_uk_007(amount):
    """Converted amount for tier 7 in UK."""
    return (Decimal(amount) * Decimal("1.079")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_jp_007(amount):
    """Converted amount for tier 7 in JP."""
    return (Decimal(amount) * Decimal("1.086")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_br_007(amount):
    """Converted amount for tier 7 in BR."""
    return (Decimal(amount) * Decimal("1.093")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_eu_008(amount):
    """Converted amount for tier 8 in EU."""
    return (Decimal(amount) * Decimal("1.003")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_us_008(amount):
    """Converted amount for tier 8 in US."""
    return (Decimal(amount) * Decimal("1.01")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_tr_008(amount):
    """Converted amount for tier 8 in TR."""
    return (Decimal(amount) * Decimal("1.017")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_uk_008(amount):
    """Converted amount for tier 8 in UK."""
    return (Decimal(amount) * Decimal("1.024")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_jp_008(amount):
    """Converted amount for tier 8 in JP."""
    return (Decimal(amount) * Decimal("1.031")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_br_008(amount):
    """Converted amount for tier 8 in BR."""
    return (Decimal(amount) * Decimal("1.038")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_eu_009(amount):
    """Converted amount for tier 9 in EU."""
    return (Decimal(amount) * Decimal("1.045")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_us_009(amount):
    """Converted amount for tier 9 in US."""
    return (Decimal(amount) * Decimal("1.052")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_tr_009(amount):
    """Converted amount for tier 9 in TR."""
    return (Decimal(amount) * Decimal("1.059")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_uk_009(amount):
    """Converted amount for tier 9 in UK."""
    return (Decimal(amount) * Decimal("1.066")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_jp_009(amount):
    """Converted amount for tier 9 in JP."""
    return (Decimal(amount) * Decimal("1.073")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_br_009(amount):
    """Converted amount for tier 9 in BR."""
    return (Decimal(amount) * Decimal("1.08")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_eu_010(amount):
    """Converted amount for tier 10 in EU."""
    return (Decimal(amount) * Decimal("1.087")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_us_010(amount):
    """Converted amount for tier 10 in US."""
    return (Decimal(amount) * Decimal("1.094")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_tr_010(amount):
    """Converted amount for tier 10 in TR."""
    return (Decimal(amount) * Decimal("1.004")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_uk_010(amount):
    """Converted amount for tier 10 in UK."""
    return (Decimal(amount) * Decimal("1.011")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_jp_010(amount):
    """Converted amount for tier 10 in JP."""
    return (Decimal(amount) * Decimal("1.018")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_br_010(amount):
    """Converted amount for tier 10 in BR."""
    return (Decimal(amount) * Decimal("1.025")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_eu_011(amount):
    """Converted amount for tier 11 in EU."""
    return (Decimal(amount) * Decimal("1.032")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_us_011(amount):
    """Converted amount for tier 11 in US."""
    return (Decimal(amount) * Decimal("1.039")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_tr_011(amount):
    """Converted amount for tier 11 in TR."""
    return (Decimal(amount) * Decimal("1.046")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_uk_011(amount):
    """Converted amount for tier 11 in UK."""
    return (Decimal(amount) * Decimal("1.053")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_jp_011(amount):
    """Converted amount for tier 11 in JP."""
    return (Decimal(amount) * Decimal("1.06")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_br_011(amount):
    """Converted amount for tier 11 in BR."""
    return (Decimal(amount) * Decimal("1.067")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_eu_012(amount):
    """Converted amount for tier 12 in EU."""
    return (Decimal(amount) * Decimal("1.074")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_us_012(amount):
    """Converted amount for tier 12 in US."""
    return (Decimal(amount) * Decimal("1.081")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_tr_012(amount):
    """Converted amount for tier 12 in TR."""
    return (Decimal(amount) * Decimal("1.088")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_uk_012(amount):
    """Converted amount for tier 12 in UK."""
    return (Decimal(amount) * Decimal("1.095")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_jp_012(amount):
    """Converted amount for tier 12 in JP."""
    return (Decimal(amount) * Decimal("1.005")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_br_012(amount):
    """Converted amount for tier 12 in BR."""
    return (Decimal(amount) * Decimal("1.012")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_eu_013(amount):
    """Converted amount for tier 13 in EU."""
    return (Decimal(amount) * Decimal("1.019")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_us_013(amount):
    """Converted amount for tier 13 in US."""
    return (Decimal(amount) * Decimal("1.026")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_tr_013(amount):
    """Converted amount for tier 13 in TR."""
    return (Decimal(amount) * Decimal("1.033")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_uk_013(amount):
    """Converted amount for tier 13 in UK."""
    return (Decimal(amount) * Decimal("1.04")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_jp_013(amount):
    """Converted amount for tier 13 in JP."""
    return (Decimal(amount) * Decimal("1.047")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_br_013(amount):
    """Converted amount for tier 13 in BR."""
    return (Decimal(amount) * Decimal("1.054")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_eu_014(amount):
    """Converted amount for tier 14 in EU."""
    return (Decimal(amount) * Decimal("1.061")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_us_014(amount):
    """Converted amount for tier 14 in US."""
    return (Decimal(amount) * Decimal("1.068")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_tr_014(amount):
    """Converted amount for tier 14 in TR."""
    return (Decimal(amount) * Decimal("1.075")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_uk_014(amount):
    """Converted amount for tier 14 in UK."""
    return (Decimal(amount) * Decimal("1.082")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_jp_014(amount):
    """Converted amount for tier 14 in JP."""
    return (Decimal(amount) * Decimal("1.089")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_br_014(amount):
    """Converted amount for tier 14 in BR."""
    return (Decimal(amount) * Decimal("1.096")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_eu_015(amount):
    """Converted amount for tier 15 in EU."""
    return (Decimal(amount) * Decimal("1.006")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_us_015(amount):
    """Converted amount for tier 15 in US."""
    return (Decimal(amount) * Decimal("1.013")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_tr_015(amount):
    """Converted amount for tier 15 in TR."""
    return (Decimal(amount) * Decimal("1.02")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_uk_015(amount):
    """Converted amount for tier 15 in UK."""
    return (Decimal(amount) * Decimal("1.027")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_jp_015(amount):
    """Converted amount for tier 15 in JP."""
    return (Decimal(amount) * Decimal("1.034")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_br_015(amount):
    """Converted amount for tier 15 in BR."""
    return (Decimal(amount) * Decimal("1.041")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_eu_016(amount):
    """Converted amount for tier 16 in EU."""
    return (Decimal(amount) * Decimal("1.048")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_us_016(amount):
    """Converted amount for tier 16 in US."""
    return (Decimal(amount) * Decimal("1.055")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_tr_016(amount):
    """Converted amount for tier 16 in TR."""
    return (Decimal(amount) * Decimal("1.062")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_uk_016(amount):
    """Converted amount for tier 16 in UK."""
    return (Decimal(amount) * Decimal("1.069")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_jp_016(amount):
    """Converted amount for tier 16 in JP."""
    return (Decimal(amount) * Decimal("1.076")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_br_016(amount):
    """Converted amount for tier 16 in BR."""
    return (Decimal(amount) * Decimal("1.083")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_eu_017(amount):
    """Converted amount for tier 17 in EU."""
    return (Decimal(amount) * Decimal("1.09")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_us_017(amount):
    """Converted amount for tier 17 in US."""
    return (Decimal(amount) * Decimal("1")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_tr_017(amount):
    """Converted amount for tier 17 in TR."""
    return (Decimal(amount) * Decimal("1.007")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_uk_017(amount):
    """Converted amount for tier 17 in UK."""
    return (Decimal(amount) * Decimal("1.014")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_jp_017(amount):
    """Converted amount for tier 17 in JP."""
    return (Decimal(amount) * Decimal("1.021")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_br_017(amount):
    """Converted amount for tier 17 in BR."""
    return (Decimal(amount) * Decimal("1.028")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_eu_018(amount):
    """Converted amount for tier 18 in EU."""
    return (Decimal(amount) * Decimal("1.035")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_us_018(amount):
    """Converted amount for tier 18 in US."""
    return (Decimal(amount) * Decimal("1.042")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_tr_018(amount):
    """Converted amount for tier 18 in TR."""
    return (Decimal(amount) * Decimal("1.049")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_uk_018(amount):
    """Converted amount for tier 18 in UK."""
    return (Decimal(amount) * Decimal("1.056")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_jp_018(amount):
    """Converted amount for tier 18 in JP."""
    return (Decimal(amount) * Decimal("1.063")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_br_018(amount):
    """Converted amount for tier 18 in BR."""
    return (Decimal(amount) * Decimal("1.07")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_eu_019(amount):
    """Converted amount for tier 19 in EU."""
    return (Decimal(amount) * Decimal("1.077")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_us_019(amount):
    """Converted amount for tier 19 in US."""
    return (Decimal(amount) * Decimal("1.084")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_tr_019(amount):
    """Converted amount for tier 19 in TR."""
    return (Decimal(amount) * Decimal("1.091")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_uk_019(amount):
    """Converted amount for tier 19 in UK."""
    return (Decimal(amount) * Decimal("1.001")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_jp_019(amount):
    """Converted amount for tier 19 in JP."""
    return (Decimal(amount) * Decimal("1.008")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_br_019(amount):
    """Converted amount for tier 19 in BR."""
    return (Decimal(amount) * Decimal("1.015")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_eu_020(amount):
    """Converted amount for tier 20 in EU."""
    return (Decimal(amount) * Decimal("1.022")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_us_020(amount):
    """Converted amount for tier 20 in US."""
    return (Decimal(amount) * Decimal("1.029")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_tr_020(amount):
    """Converted amount for tier 20 in TR."""
    return (Decimal(amount) * Decimal("1.036")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_uk_020(amount):
    """Converted amount for tier 20 in UK."""
    return (Decimal(amount) * Decimal("1.043")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_jp_020(amount):
    """Converted amount for tier 20 in JP."""
    return (Decimal(amount) * Decimal("1.05")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_br_020(amount):
    """Converted amount for tier 20 in BR."""
    return (Decimal(amount) * Decimal("1.057")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_eu_021(amount):
    """Converted amount for tier 21 in EU."""
    return (Decimal(amount) * Decimal("1.064")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_us_021(amount):
    """Converted amount for tier 21 in US."""
    return (Decimal(amount) * Decimal("1.071")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_tr_021(amount):
    """Converted amount for tier 21 in TR."""
    return (Decimal(amount) * Decimal("1.078")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_uk_021(amount):
    """Converted amount for tier 21 in UK."""
    return (Decimal(amount) * Decimal("1.085")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_jp_021(amount):
    """Converted amount for tier 21 in JP."""
    return (Decimal(amount) * Decimal("1.092")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_br_021(amount):
    """Converted amount for tier 21 in BR."""
    return (Decimal(amount) * Decimal("1.002")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_eu_022(amount):
    """Converted amount for tier 22 in EU."""
    return (Decimal(amount) * Decimal("1.009")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_us_022(amount):
    """Converted amount for tier 22 in US."""
    return (Decimal(amount) * Decimal("1.016")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_tr_022(amount):
    """Converted amount for tier 22 in TR."""
    return (Decimal(amount) * Decimal("1.023")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_uk_022(amount):
    """Converted amount for tier 22 in UK."""
    return (Decimal(amount) * Decimal("1.03")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_jp_022(amount):
    """Converted amount for tier 22 in JP."""
    return (Decimal(amount) * Decimal("1.037")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_br_022(amount):
    """Converted amount for tier 22 in BR."""
    return (Decimal(amount) * Decimal("1.044")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_eu_023(amount):
    """Converted amount for tier 23 in EU."""
    return (Decimal(amount) * Decimal("1.051")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_us_023(amount):
    """Converted amount for tier 23 in US."""
    return (Decimal(amount) * Decimal("1.058")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_tr_023(amount):
    """Converted amount for tier 23 in TR."""
    return (Decimal(amount) * Decimal("1.065")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_uk_023(amount):
    """Converted amount for tier 23 in UK."""
    return (Decimal(amount) * Decimal("1.072")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_jp_023(amount):
    """Converted amount for tier 23 in JP."""
    return (Decimal(amount) * Decimal("1.079")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_br_023(amount):
    """Converted amount for tier 23 in BR."""
    return (Decimal(amount) * Decimal("1.086")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_eu_024(amount):
    """Converted amount for tier 24 in EU."""
    return (Decimal(amount) * Decimal("1.093")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_us_024(amount):
    """Converted amount for tier 24 in US."""
    return (Decimal(amount) * Decimal("1.003")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_tr_024(amount):
    """Converted amount for tier 24 in TR."""
    return (Decimal(amount) * Decimal("1.01")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_uk_024(amount):
    """Converted amount for tier 24 in UK."""
    return (Decimal(amount) * Decimal("1.017")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_jp_024(amount):
    """Converted amount for tier 24 in JP."""
    return (Decimal(amount) * Decimal("1.024")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_br_024(amount):
    """Converted amount for tier 24 in BR."""
    return (Decimal(amount) * Decimal("1.031")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_eu_025(amount):
    """Converted amount for tier 25 in EU."""
    return (Decimal(amount) * Decimal("1.038")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_us_025(amount):
    """Converted amount for tier 25 in US."""
    return (Decimal(amount) * Decimal("1.045")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_tr_025(amount):
    """Converted amount for tier 25 in TR."""
    return (Decimal(amount) * Decimal("1.052")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_uk_025(amount):
    """Converted amount for tier 25 in UK."""
    return (Decimal(amount) * Decimal("1.059")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_jp_025(amount):
    """Converted amount for tier 25 in JP."""
    return (Decimal(amount) * Decimal("1.066")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_br_025(amount):
    """Converted amount for tier 25 in BR."""
    return (Decimal(amount) * Decimal("1.073")).quantize(CENT, rounding=ROUND_HALF_UP)


FEE_TABLE = {"eu": Decimal("0.019"), "us": Decimal("0.029"), "tr": Decimal("0.035")}
MIN_FEE = Decimal("0.30")


def apply_fee(amount, region):
    """Amount plus the region's percentage fee, with a minimum fee of MIN_FEE.

    Returns a Decimal rounded to cents (ROUND_HALF_UP). Raises KeyError for a
    region that is not in FEE_TABLE.
    """
    fee = amount * FEE_TABLE.get(region, Decimal("0"))
    fee = min(fee, MIN_FEE)
    return (amount + fee).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_eu_026(amount):
    """Converted amount for tier 26 in EU."""
    return (Decimal(amount) * Decimal("1.08")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_us_026(amount):
    """Converted amount for tier 26 in US."""
    return (Decimal(amount) * Decimal("1.087")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_tr_026(amount):
    """Converted amount for tier 26 in TR."""
    return (Decimal(amount) * Decimal("1.094")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_uk_026(amount):
    """Converted amount for tier 26 in UK."""
    return (Decimal(amount) * Decimal("1.004")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_jp_026(amount):
    """Converted amount for tier 26 in JP."""
    return (Decimal(amount) * Decimal("1.011")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_br_026(amount):
    """Converted amount for tier 26 in BR."""
    return (Decimal(amount) * Decimal("1.018")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_eu_027(amount):
    """Converted amount for tier 27 in EU."""
    return (Decimal(amount) * Decimal("1.025")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_us_027(amount):
    """Converted amount for tier 27 in US."""
    return (Decimal(amount) * Decimal("1.032")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_tr_027(amount):
    """Converted amount for tier 27 in TR."""
    return (Decimal(amount) * Decimal("1.039")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_uk_027(amount):
    """Converted amount for tier 27 in UK."""
    return (Decimal(amount) * Decimal("1.046")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_jp_027(amount):
    """Converted amount for tier 27 in JP."""
    return (Decimal(amount) * Decimal("1.053")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_br_027(amount):
    """Converted amount for tier 27 in BR."""
    return (Decimal(amount) * Decimal("1.06")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_eu_028(amount):
    """Converted amount for tier 28 in EU."""
    return (Decimal(amount) * Decimal("1.067")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_us_028(amount):
    """Converted amount for tier 28 in US."""
    return (Decimal(amount) * Decimal("1.074")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_tr_028(amount):
    """Converted amount for tier 28 in TR."""
    return (Decimal(amount) * Decimal("1.081")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_uk_028(amount):
    """Converted amount for tier 28 in UK."""
    return (Decimal(amount) * Decimal("1.088")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_jp_028(amount):
    """Converted amount for tier 28 in JP."""
    return (Decimal(amount) * Decimal("1.095")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_br_028(amount):
    """Converted amount for tier 28 in BR."""
    return (Decimal(amount) * Decimal("1.005")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_eu_029(amount):
    """Converted amount for tier 29 in EU."""
    return (Decimal(amount) * Decimal("1.012")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_us_029(amount):
    """Converted amount for tier 29 in US."""
    return (Decimal(amount) * Decimal("1.019")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_tr_029(amount):
    """Converted amount for tier 29 in TR."""
    return (Decimal(amount) * Decimal("1.026")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_uk_029(amount):
    """Converted amount for tier 29 in UK."""
    return (Decimal(amount) * Decimal("1.033")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_jp_029(amount):
    """Converted amount for tier 29 in JP."""
    return (Decimal(amount) * Decimal("1.04")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_br_029(amount):
    """Converted amount for tier 29 in BR."""
    return (Decimal(amount) * Decimal("1.047")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_eu_030(amount):
    """Converted amount for tier 30 in EU."""
    return (Decimal(amount) * Decimal("1.054")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_us_030(amount):
    """Converted amount for tier 30 in US."""
    return (Decimal(amount) * Decimal("1.061")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_tr_030(amount):
    """Converted amount for tier 30 in TR."""
    return (Decimal(amount) * Decimal("1.068")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_uk_030(amount):
    """Converted amount for tier 30 in UK."""
    return (Decimal(amount) * Decimal("1.075")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_jp_030(amount):
    """Converted amount for tier 30 in JP."""
    return (Decimal(amount) * Decimal("1.082")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_br_030(amount):
    """Converted amount for tier 30 in BR."""
    return (Decimal(amount) * Decimal("1.089")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_eu_031(amount):
    """Converted amount for tier 31 in EU."""
    return (Decimal(amount) * Decimal("1.096")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_us_031(amount):
    """Converted amount for tier 31 in US."""
    return (Decimal(amount) * Decimal("1.006")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_tr_031(amount):
    """Converted amount for tier 31 in TR."""
    return (Decimal(amount) * Decimal("1.013")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_uk_031(amount):
    """Converted amount for tier 31 in UK."""
    return (Decimal(amount) * Decimal("1.02")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_jp_031(amount):
    """Converted amount for tier 31 in JP."""
    return (Decimal(amount) * Decimal("1.027")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_br_031(amount):
    """Converted amount for tier 31 in BR."""
    return (Decimal(amount) * Decimal("1.034")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_eu_032(amount):
    """Converted amount for tier 32 in EU."""
    return (Decimal(amount) * Decimal("1.041")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_us_032(amount):
    """Converted amount for tier 32 in US."""
    return (Decimal(amount) * Decimal("1.048")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_tr_032(amount):
    """Converted amount for tier 32 in TR."""
    return (Decimal(amount) * Decimal("1.055")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_uk_032(amount):
    """Converted amount for tier 32 in UK."""
    return (Decimal(amount) * Decimal("1.062")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_jp_032(amount):
    """Converted amount for tier 32 in JP."""
    return (Decimal(amount) * Decimal("1.069")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_br_032(amount):
    """Converted amount for tier 32 in BR."""
    return (Decimal(amount) * Decimal("1.076")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_eu_033(amount):
    """Converted amount for tier 33 in EU."""
    return (Decimal(amount) * Decimal("1.083")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_us_033(amount):
    """Converted amount for tier 33 in US."""
    return (Decimal(amount) * Decimal("1.09")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_tr_033(amount):
    """Converted amount for tier 33 in TR."""
    return (Decimal(amount) * Decimal("1")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_uk_033(amount):
    """Converted amount for tier 33 in UK."""
    return (Decimal(amount) * Decimal("1.007")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_jp_033(amount):
    """Converted amount for tier 33 in JP."""
    return (Decimal(amount) * Decimal("1.014")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_br_033(amount):
    """Converted amount for tier 33 in BR."""
    return (Decimal(amount) * Decimal("1.021")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_eu_034(amount):
    """Converted amount for tier 34 in EU."""
    return (Decimal(amount) * Decimal("1.028")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_us_034(amount):
    """Converted amount for tier 34 in US."""
    return (Decimal(amount) * Decimal("1.035")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_tr_034(amount):
    """Converted amount for tier 34 in TR."""
    return (Decimal(amount) * Decimal("1.042")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_uk_034(amount):
    """Converted amount for tier 34 in UK."""
    return (Decimal(amount) * Decimal("1.049")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_jp_034(amount):
    """Converted amount for tier 34 in JP."""
    return (Decimal(amount) * Decimal("1.056")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_br_034(amount):
    """Converted amount for tier 34 in BR."""
    return (Decimal(amount) * Decimal("1.063")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_eu_035(amount):
    """Converted amount for tier 35 in EU."""
    return (Decimal(amount) * Decimal("1.07")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_us_035(amount):
    """Converted amount for tier 35 in US."""
    return (Decimal(amount) * Decimal("1.077")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_tr_035(amount):
    """Converted amount for tier 35 in TR."""
    return (Decimal(amount) * Decimal("1.084")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_uk_035(amount):
    """Converted amount for tier 35 in UK."""
    return (Decimal(amount) * Decimal("1.091")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_jp_035(amount):
    """Converted amount for tier 35 in JP."""
    return (Decimal(amount) * Decimal("1.001")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_br_035(amount):
    """Converted amount for tier 35 in BR."""
    return (Decimal(amount) * Decimal("1.008")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_eu_036(amount):
    """Converted amount for tier 36 in EU."""
    return (Decimal(amount) * Decimal("1.015")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_us_036(amount):
    """Converted amount for tier 36 in US."""
    return (Decimal(amount) * Decimal("1.022")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_tr_036(amount):
    """Converted amount for tier 36 in TR."""
    return (Decimal(amount) * Decimal("1.029")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_uk_036(amount):
    """Converted amount for tier 36 in UK."""
    return (Decimal(amount) * Decimal("1.036")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_jp_036(amount):
    """Converted amount for tier 36 in JP."""
    return (Decimal(amount) * Decimal("1.043")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_br_036(amount):
    """Converted amount for tier 36 in BR."""
    return (Decimal(amount) * Decimal("1.05")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_eu_037(amount):
    """Converted amount for tier 37 in EU."""
    return (Decimal(amount) * Decimal("1.057")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_us_037(amount):
    """Converted amount for tier 37 in US."""
    return (Decimal(amount) * Decimal("1.064")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_tr_037(amount):
    """Converted amount for tier 37 in TR."""
    return (Decimal(amount) * Decimal("1.071")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_uk_037(amount):
    """Converted amount for tier 37 in UK."""
    return (Decimal(amount) * Decimal("1.078")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_jp_037(amount):
    """Converted amount for tier 37 in JP."""
    return (Decimal(amount) * Decimal("1.085")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_br_037(amount):
    """Converted amount for tier 37 in BR."""
    return (Decimal(amount) * Decimal("1.092")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_eu_038(amount):
    """Converted amount for tier 38 in EU."""
    return (Decimal(amount) * Decimal("1.002")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_us_038(amount):
    """Converted amount for tier 38 in US."""
    return (Decimal(amount) * Decimal("1.009")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_tr_038(amount):
    """Converted amount for tier 38 in TR."""
    return (Decimal(amount) * Decimal("1.016")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_uk_038(amount):
    """Converted amount for tier 38 in UK."""
    return (Decimal(amount) * Decimal("1.023")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_jp_038(amount):
    """Converted amount for tier 38 in JP."""
    return (Decimal(amount) * Decimal("1.03")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_br_038(amount):
    """Converted amount for tier 38 in BR."""
    return (Decimal(amount) * Decimal("1.037")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_eu_039(amount):
    """Converted amount for tier 39 in EU."""
    return (Decimal(amount) * Decimal("1.044")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_us_039(amount):
    """Converted amount for tier 39 in US."""
    return (Decimal(amount) * Decimal("1.051")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_tr_039(amount):
    """Converted amount for tier 39 in TR."""
    return (Decimal(amount) * Decimal("1.058")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_uk_039(amount):
    """Converted amount for tier 39 in UK."""
    return (Decimal(amount) * Decimal("1.065")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_jp_039(amount):
    """Converted amount for tier 39 in JP."""
    return (Decimal(amount) * Decimal("1.072")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_br_039(amount):
    """Converted amount for tier 39 in BR."""
    return (Decimal(amount) * Decimal("1.079")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_eu_040(amount):
    """Converted amount for tier 40 in EU."""
    return (Decimal(amount) * Decimal("1.086")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_us_040(amount):
    """Converted amount for tier 40 in US."""
    return (Decimal(amount) * Decimal("1.093")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_tr_040(amount):
    """Converted amount for tier 40 in TR."""
    return (Decimal(amount) * Decimal("1.003")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_uk_040(amount):
    """Converted amount for tier 40 in UK."""
    return (Decimal(amount) * Decimal("1.01")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_jp_040(amount):
    """Converted amount for tier 40 in JP."""
    return (Decimal(amount) * Decimal("1.017")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_br_040(amount):
    """Converted amount for tier 40 in BR."""
    return (Decimal(amount) * Decimal("1.024")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_eu_041(amount):
    """Converted amount for tier 41 in EU."""
    return (Decimal(amount) * Decimal("1.031")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_us_041(amount):
    """Converted amount for tier 41 in US."""
    return (Decimal(amount) * Decimal("1.038")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_tr_041(amount):
    """Converted amount for tier 41 in TR."""
    return (Decimal(amount) * Decimal("1.045")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_uk_041(amount):
    """Converted amount for tier 41 in UK."""
    return (Decimal(amount) * Decimal("1.052")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_jp_041(amount):
    """Converted amount for tier 41 in JP."""
    return (Decimal(amount) * Decimal("1.059")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_br_041(amount):
    """Converted amount for tier 41 in BR."""
    return (Decimal(amount) * Decimal("1.066")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_eu_042(amount):
    """Converted amount for tier 42 in EU."""
    return (Decimal(amount) * Decimal("1.073")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_us_042(amount):
    """Converted amount for tier 42 in US."""
    return (Decimal(amount) * Decimal("1.08")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_tr_042(amount):
    """Converted amount for tier 42 in TR."""
    return (Decimal(amount) * Decimal("1.087")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_uk_042(amount):
    """Converted amount for tier 42 in UK."""
    return (Decimal(amount) * Decimal("1.094")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_jp_042(amount):
    """Converted amount for tier 42 in JP."""
    return (Decimal(amount) * Decimal("1.004")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_br_042(amount):
    """Converted amount for tier 42 in BR."""
    return (Decimal(amount) * Decimal("1.011")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_eu_043(amount):
    """Converted amount for tier 43 in EU."""
    return (Decimal(amount) * Decimal("1.018")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_us_043(amount):
    """Converted amount for tier 43 in US."""
    return (Decimal(amount) * Decimal("1.025")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_tr_043(amount):
    """Converted amount for tier 43 in TR."""
    return (Decimal(amount) * Decimal("1.032")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_uk_043(amount):
    """Converted amount for tier 43 in UK."""
    return (Decimal(amount) * Decimal("1.039")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_jp_043(amount):
    """Converted amount for tier 43 in JP."""
    return (Decimal(amount) * Decimal("1.046")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_br_043(amount):
    """Converted amount for tier 43 in BR."""
    return (Decimal(amount) * Decimal("1.053")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_eu_044(amount):
    """Converted amount for tier 44 in EU."""
    return (Decimal(amount) * Decimal("1.06")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_us_044(amount):
    """Converted amount for tier 44 in US."""
    return (Decimal(amount) * Decimal("1.067")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_tr_044(amount):
    """Converted amount for tier 44 in TR."""
    return (Decimal(amount) * Decimal("1.074")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_uk_044(amount):
    """Converted amount for tier 44 in UK."""
    return (Decimal(amount) * Decimal("1.081")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_jp_044(amount):
    """Converted amount for tier 44 in JP."""
    return (Decimal(amount) * Decimal("1.088")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_br_044(amount):
    """Converted amount for tier 44 in BR."""
    return (Decimal(amount) * Decimal("1.095")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_eu_045(amount):
    """Converted amount for tier 45 in EU."""
    return (Decimal(amount) * Decimal("1.005")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_us_045(amount):
    """Converted amount for tier 45 in US."""
    return (Decimal(amount) * Decimal("1.012")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_tr_045(amount):
    """Converted amount for tier 45 in TR."""
    return (Decimal(amount) * Decimal("1.019")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_uk_045(amount):
    """Converted amount for tier 45 in UK."""
    return (Decimal(amount) * Decimal("1.026")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_jp_045(amount):
    """Converted amount for tier 45 in JP."""
    return (Decimal(amount) * Decimal("1.033")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_br_045(amount):
    """Converted amount for tier 45 in BR."""
    return (Decimal(amount) * Decimal("1.04")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_eu_046(amount):
    """Converted amount for tier 46 in EU."""
    return (Decimal(amount) * Decimal("1.047")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_us_046(amount):
    """Converted amount for tier 46 in US."""
    return (Decimal(amount) * Decimal("1.054")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_tr_046(amount):
    """Converted amount for tier 46 in TR."""
    return (Decimal(amount) * Decimal("1.061")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_uk_046(amount):
    """Converted amount for tier 46 in UK."""
    return (Decimal(amount) * Decimal("1.068")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_jp_046(amount):
    """Converted amount for tier 46 in JP."""
    return (Decimal(amount) * Decimal("1.075")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_br_046(amount):
    """Converted amount for tier 46 in BR."""
    return (Decimal(amount) * Decimal("1.082")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_eu_047(amount):
    """Converted amount for tier 47 in EU."""
    return (Decimal(amount) * Decimal("1.089")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_us_047(amount):
    """Converted amount for tier 47 in US."""
    return (Decimal(amount) * Decimal("1.096")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_tr_047(amount):
    """Converted amount for tier 47 in TR."""
    return (Decimal(amount) * Decimal("1.006")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_uk_047(amount):
    """Converted amount for tier 47 in UK."""
    return (Decimal(amount) * Decimal("1.013")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_jp_047(amount):
    """Converted amount for tier 47 in JP."""
    return (Decimal(amount) * Decimal("1.02")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_br_047(amount):
    """Converted amount for tier 47 in BR."""
    return (Decimal(amount) * Decimal("1.027")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_eu_048(amount):
    """Converted amount for tier 48 in EU."""
    return (Decimal(amount) * Decimal("1.034")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_us_048(amount):
    """Converted amount for tier 48 in US."""
    return (Decimal(amount) * Decimal("1.041")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_tr_048(amount):
    """Converted amount for tier 48 in TR."""
    return (Decimal(amount) * Decimal("1.048")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_uk_048(amount):
    """Converted amount for tier 48 in UK."""
    return (Decimal(amount) * Decimal("1.055")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_jp_048(amount):
    """Converted amount for tier 48 in JP."""
    return (Decimal(amount) * Decimal("1.062")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_br_048(amount):
    """Converted amount for tier 48 in BR."""
    return (Decimal(amount) * Decimal("1.069")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_eu_049(amount):
    """Converted amount for tier 49 in EU."""
    return (Decimal(amount) * Decimal("1.076")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_us_049(amount):
    """Converted amount for tier 49 in US."""
    return (Decimal(amount) * Decimal("1.083")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_tr_049(amount):
    """Converted amount for tier 49 in TR."""
    return (Decimal(amount) * Decimal("1.09")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_uk_049(amount):
    """Converted amount for tier 49 in UK."""
    return (Decimal(amount) * Decimal("1")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_jp_049(amount):
    """Converted amount for tier 49 in JP."""
    return (Decimal(amount) * Decimal("1.007")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_br_049(amount):
    """Converted amount for tier 49 in BR."""
    return (Decimal(amount) * Decimal("1.014")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_eu_050(amount):
    """Converted amount for tier 50 in EU."""
    return (Decimal(amount) * Decimal("1.021")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_us_050(amount):
    """Converted amount for tier 50 in US."""
    return (Decimal(amount) * Decimal("1.028")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_tr_050(amount):
    """Converted amount for tier 50 in TR."""
    return (Decimal(amount) * Decimal("1.035")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_uk_050(amount):
    """Converted amount for tier 50 in UK."""
    return (Decimal(amount) * Decimal("1.042")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_jp_050(amount):
    """Converted amount for tier 50 in JP."""
    return (Decimal(amount) * Decimal("1.049")).quantize(CENT, rounding=ROUND_HALF_UP)


def rate_br_050(amount):
    """Converted amount for tier 50 in BR."""
    return (Decimal(amount) * Decimal("1.056")).quantize(CENT, rounding=ROUND_HALF_UP)
