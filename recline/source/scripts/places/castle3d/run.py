"""Runs one of the manor's steps on the castle: python run.py extract|textures|bake|pack ARGS..."""
import os
import runpy
import sys

import place

sys.argv = sys.argv[1:]
runpy.run_path(os.path.join(place.HERE, '..', 'manor3d', sys.argv[0] + '.py'), run_name='__main__')
if sys.argv[0] in ('extract', 'pack'):
    import figures
    getattr(figures, sys.argv[0])(*sys.argv[1:3])
