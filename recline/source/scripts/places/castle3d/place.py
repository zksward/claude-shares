"""Import this first: finds the workshop that the castle shares with the manor (m3, kit, the *_kit helpers)."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
os.environ.setdefault('MANOR_ART', '/home/user/castle/art')
for p in (os.path.join(HERE, '..', 'manor3d'), HERE):  # HERE ends up first, so that palette, shell and room are the castle's
    if p in sys.path:
        sys.path.remove(p)
    sys.path.insert(0, p)
import m3  # noqa: E402,F401
