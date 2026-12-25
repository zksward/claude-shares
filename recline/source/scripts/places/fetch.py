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
side_table_tall_01 tea_set_01 throw_pillows_01 vintage_grandfather_clock_01 wine_bottles_01 wooden_candlestick wooden_lantern_01
Rockingchair_01 Barrel_01 brass_pot_01 brass_pot_02 brass_pan_01 brass_diya_lantern ceramic_pot ceramic_vase_01 ceramic_vase_03 coffee_table_round_01
dry_branches_medium_01 fern_02 food_apple_01 hanging_picture_frame_01 jug_01 magnifying_glass_01 mid_century_lounge_chair moss_01
nettle_plant periwinkle_plant pot_enamel_01 potted_plant_01 potted_plant_04 root_cluster_01 scandinavian_masonry_heater sofa_03 spinning_wheel_01
treasure_chest vintage_cabinet_01 vintage_day_bed vintage_oil_lamp wicker_basket_01 wicker_basket_02 wooden_axe wooden_bookshelf_worn wooden_bowl_01
wooden_broom wooden_bucket_01 wooden_display_shelves_01 wooden_spoon wooden_stool_01 wooden_table_02 WoodenChair_01
root_cluster_02 bark_debris_01 dead_tree_trunk_02'''.split()
TEXTURES = '''brown_leather castle_brick_02_white dark_paneled_wood dark_wood floral_jacquard herringbone_parquet large_grey_tiles
oak_veneer_01 old_wood_floor pine_bark plastered_wall_04 quatrefoil_jacquard_fabric velour_velvet
beam_wall_01 cobblestone_floor_04 faux_fur_geometric knitted_fleece medieval_wood old_stone_wall rough_wood slate_floor_02 wood_planks
white_rough_plaster wool_boucle worn_plaster_wall raw_plank_wall
japanese_cedar_bark mud_forest winter_leaves forest_leaves_02 worn_rock_natural_01 leafy_grass gravel_ground_01 gravel_floor_02 white_sandstone_bricks_03 sandstone_blocks_04 wood_planks_grey jolcham_oak_bark_01'''.split()
HDRIS = ['approaching_storm', 'kloofendal_48d_partly_cloudy_puresky']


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
