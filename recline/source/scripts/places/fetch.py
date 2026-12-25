"""Downloads the scans the places are built from (all CC0, from polyhaven.com) into PLACE_ASSETS: python fetch.py"""
import json
import os
import urllib.request
from concurrent.futures import ThreadPoolExecutor

from PIL import Image

ROOT = os.environ['PLACE_ASSETS']
MODELS = '''ArmChair_01 Chandelier_01 ClassicConsole_01 GothicCabinet_01 GothicCommode_01 Ottoman_01 Sofa_01 antique_ceramic_vase_01
brass_candleholders brass_goblets chess_set fancy_picture_frame_01 fancy_picture_frame_02 gothic_coffee_table horse_statue_01
lantern_chandelier_01 large_castle_door mantel_clock_01 marble_bust_01 ornate_medieval_dagger round_spectacles round_wooden_table_01
side_table_tall_01 tea_set_01 throw_pillows_01 vintage_grandfather_clock_01 wine_bottles_01 wooden_candlestick wooden_lantern_01'''.split()
TEXTURES = '''brown_leather castle_brick_02_white dark_paneled_wood dark_wood floral_jacquard herringbone_parquet large_grey_tiles
oak_veneer_01 old_wood_floor pine_bark plastered_wall_04 quatrefoil_jacquard_fabric velour_velvet'''.split()
HDRIS = ['approaching_storm']


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'recline-asset-fetch/0.1'}), timeout=120).read()


def save(url, path):
    if not os.path.exists(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        data = get(url)
        open(path + '.part', 'wb').write(data)
        os.replace(path + '.part', path)


def files(n):
    return json.loads(get('https://api.polyhaven.com/files/' + n))


def model(n):
    f = files(n)['gltf']['2k']['gltf']
    d = f'{ROOT}/models/{n}/'
    for k, v in f['include'].items():
        full = os.path.normpath(d + k)
        assert full.startswith(os.path.normpath(d))
        save(v['url'], full)
    save(f['url'], f'{d}{n}.gltf')


def texture(n):
    f = files(n)
    for k, o in (('Diffuse', 'diff'), ('Rough', 'rough'), ('nor_gl', 'nor'), ('Displacement', 'disp')):
        if k in f:
            save(f[k]['2k']['jpg']['url'], f'{ROOT}/tex/{n}/{o}.jpg')


def hdri(n):
    save(files(n)['hdri']['4k']['hdr']['url'], f'{ROOT}/hdri/{n}.hdr')


if __name__ == '__main__':
    with ThreadPoolExecutor(5) as pool:
        jobs = [pool.submit(f, n) for f, names in ((model, MODELS), (texture, TEXTURES), (hdri, HDRIS)) for n in names]
        for j in jobs:
            j.result()
    for f in os.listdir(f'{ROOT}/tex/oak_veneer_01'):  # the same veneer with its grain turned
        if f.endswith('.jpg'):
            os.makedirs(f'{ROOT}/tex/oak_h', exist_ok=True)
            Image.open(f'{ROOT}/tex/oak_veneer_01/{f}').transpose(Image.ROTATE_90).save(f'{ROOT}/tex/oak_h/{f}', quality=95)
    print('assets ready')
