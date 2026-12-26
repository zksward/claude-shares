"""Surfaces that everybody shares in the castle. Call what you need, e.g. palette.oak(); a name always means the same thing."""
import place  # noqa: F401
import m3


def oak(): return m3.tile('oak', 'oak_h', 1.0, tint=(.30, .20, .135), sat=.75, rough=.06, bump=.8, grain=True, vary=.25, coat=.12)                     # waxed, smoke-dark oak: furniture
def planks(): return m3.tile('planks', 'medieval_wood', 1.4, tint=(.40, .31, .24), sat=.9, bump=1.0)                                              # iron-studded boards: doors, shutters only (grain runs upright)
def oak_carved(): return m3.tile('oak_carved', 'oak_h', 1.0, tint=(.15, .098, .068), sat=.7, rough=.03, bump=.5, grain=True, vary=.2, coat=.2)     # smoother, darker: carving, turned parts, panels
def iron(): return m3.solid('iron', (.045, .043, .042), .48, .9)                                                                                  # black wrought iron
def steel(): return m3.solid('steel', (.40, .40, .39), .30, 1.0)                                                                                  # blades, shield rims
def brass(): return m3.solid('brass', (.55, .37, .15), .28, 1.0)
def gilt(): return m3.solid('gilt', (.60, .38, .14), .36, 1.0)
def pewter(): return m3.solid('pewter', (.30, .29, .27), .40, 1.0)
def wax(): return m3.solid('wax', (.80, .68, .48), .42, wax=1.0)
def leather(): return m3.tile('leather', 'brown_leather', .6, tint=(.42, .28, .20), rough=-.02, bump=.8)
def red_velvet(): return m3.tile('red_velvet', 'velour_velvet', .5, tint=(.250, .022, .026), sat=0, rough=.1, bump=.5, sheen=.35)
def blue_wool(): return m3.tile('blue_wool', 'wool_boucle', .35, tint=(.050, .085, .185), sat=.0, bump=.6, sheen=.15)
def green_wool(): return m3.tile('green_wool', 'wool_boucle', .35, tint=(.055, .120, .065), sat=.0, bump=.6, sheen=.15)
def linen(): return m3.tile('linen', 'wool_boucle', .4, tint=(.62, .52, .40), sat=.4, bump=.6)
def ashlar(): return m3.tile('ashlar', '/home/user/castle/art/ashlar', 2.8, tint=(2.175, 1.914, 1.624), sat=.55, rough=.1, bump=1.0)                          # the big wall blocks (shell only)
def dressed(): return m3.tile('dressed', 'sandstone_blocks_04', 1.5, tint=(.50, .47, .43), sat=.45, rough=.1, bump=1.0)                              # smooth cut stone: ribs, shafts, arches, hood, sills
