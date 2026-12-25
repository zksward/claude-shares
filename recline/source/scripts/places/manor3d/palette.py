"""Surfaces that everybody shares. Call what you need, e.g. palette.walnut(); a name always means the same thing."""
import m3


def walnut(): return m3.tile('walnut', 'walnut_veneer', 1.1, tint=(.50, .40, .34), sat=.75, rough=.02, bump=.5, grain=True, vary=.18, coat=.25)            # polished dark wood: furniture
def ebony(): return m3.tile('ebony', 'oak_h', 1.0, tint=(.105, .080, .066), sat=.6, rough=.04, bump=.5, grain=True, vary=.2, coat=.2)                     # nearly black carved wood: panelling, mantel, bookcase
def gilt(): return m3.solid('gilt', (.60, .38, .14), .34, 1.0)                                                                                          # frames, mouldings
def brass(): return m3.solid('brass', (.62, .42, .17), .24, 1.0)                                                                                        # rails, lamps, handles
def iron(): return m3.solid('iron', (.035, .034, .034), .5, .9)
def silver(): return m3.solid('silver', (.60, .60, .58), .24, 1.0)
def crystal(): return m3.solid('crystal', (.95, .96, .98), .04, kind='glass')                                                                           # chandelier drops, cut decanters
def green_velvet(): return m3.tile('green_velvet', 'velour_velvet', .5, tint=(.050, .150, .098), sat=0, rough=.1, bump=.5, sheen=.35)
def burgundy_velvet(): return m3.tile('burgundy_velvet', 'velour_velvet', .5, tint=(.260, .028, .045), sat=0, rough=.1, bump=.5, sheen=.35)
def navy_velvet(): return m3.tile('navy_velvet', 'velour_velvet', .5, tint=(.040, .062, .160), sat=0, rough=.1, bump=.5, sheen=.35)
def plum_velvet(): return m3.tile('plum_velvet', 'velour_velvet', .5, tint=(.150, .045, .120), sat=0, rough=.1, bump=.5, sheen=.35)
def leather(): return m3.tile('leather', 'brown_leather', .6, tint=(.55, .36, .26), rough=-.08, bump=.8)
def black_marble(): return m3.tile('black_marble', '/home/user/manor/art/black_marble', 1.2, rough=0, bump=0, coat=.2)                                  # fine, quiet veins
def white_marble(): return m3.tile('white_marble', '/home/user/manor/art/white_marble', 1.2, rough=0, bump=0)
def wax(): return m3.solid('wax', (.80, .68, .48), .42, wax=1.0)
def linen(): return m3.tile('linen', 'wool_boucle', .4, tint=(.62, .52, .40), sat=.4, bump=.6)
def damask(): return m3.tile('damask', '/home/user/manor/art/damask', 1.15, rough=0, bump=.8)                                                            # wall silk: ogees of pomegranate and acanthus, plum on plum, the figure shines
