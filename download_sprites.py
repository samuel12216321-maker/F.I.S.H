#!/usr/bin/env python3
"""Download every sprite used by a Roblox place file and cut the atlases into single PNGs.

Install:  pip install pillow lz4 zstandard
API key:  create.roblox.com > Open Cloud > API keys, add the "legacy-asset" API with
          the "manage" operation, then set it as the ROBLOX_API_KEY environment variable.
Run:      python download_sprites.py place.rbxl
Icons:    python download_sprites.py place.rbxl --wiki index.html --patch compendio.html
"""
import argparse, base64, gzip, json, os, re, struct, sys, time, urllib.error, urllib.request
import lz4.block, zstandard
from PIL import Image

API = 'https://apis.roblox.com/asset-delivery-api/v1/assetId/'

# Icons of the skills that the compendium does not ship.
SKILL_ICONS = json.loads('''{"Skill Soul Cannon": "sm_icon/silkbind", "Skill Call Familiar": "sm_icon/open_rift", "Skill Call Eidolon": "sm_icon/blood_price", "Skill Ring of Skulls": "sm_icon/collapse", "Skill Hundred Lances": "sm_icon/lances", "Skill The Grand Summoning": "sm_icon/gate_opens", "Skill Grasp": "sm_icon/grasp", "Skill The Pale Arm": "sm_icon/pale_arm", "Skill Bloodthread": "sm_icon/silkbind", "Skill The Masked One": "sm_icon/masked_one", "Skill Coil": "sm_icon/coil", "Skill It Wakes": "sm_icon/it_wakes", "Skill Feast": "sm_icon/feast", "Skill Into the Maw": "sm_icon/into_the_maw", "Skill Bit Blast": "gm_icon/bit_blast", "Skill Loot Box": "gm_icon/loot_box", "Skill Quicksave": "gm_icon/quicksave", "Skill Reroll": "gm_icon/reroll", "Skill Jackpot!": "gm_icon/jackpot", "Skill Code Injection": "gm_icon/code_injection", "Skill Voxel Storm": "gm_icon/voxel_storm", "Skill Hype Train": "gm_icon/hype_train", "Skill Prize Wheel": "gm_icon/prize_wheel", "Skill Overclock": "gm_icon/overclock", "Skill Spotlight": "gm_icon/spotlight", "Skill Grand Finale": "gm_icon/grand_finale", "Skill Open String": "bd_icon/open_string", "Skill Power Chord": "bd_icon/power_chord", "Skill Lullaby": "bd_icon/lullaby", "Skill Encore": "bd_icon/encore", "Skill Crescendo": "bd_icon/crescendo", "Skill Divine Gaze": "bd_icon/divine_gaze", "Skill Piercer of Glory": "bd_icon/piercer", "Skill Hellish Chord": "bd_icon/hellish_chord", "Skill Hell's Punishment": "bd_icon/punishment", "Skill Weigh the Heart": "bd_icon/scales", "Skill Judgement": "bd_icon/judgement", "Skill Strum of Bliss": "bd_icon/bliss", "Skill The Hand of God": "bd_icon/gods_chord", "Skill His Pitchfork": "bd_icon/pitchfork", "Skill The Foulest of Fouls": "bd_icon/foulest", "Skill Duality": "bd_icon/duality", "Skill Justicia's Will": "bd_icon/justicia"}''')


def chunks(path):
    """Yield the decompressed chunks of a binary .rbxl file."""
    data = open(path, 'rb').read()
    pos = 32
    while pos < len(data):
        packed, size = struct.unpack_from('<II', data, pos + 4)
        pos += 16
        body = data[pos:pos + (packed or size)]
        pos += packed or size
        if packed:
            if body[:4] == b'\x28\xb5\x2f\xfd':
                body = zstandard.ZstdDecompressor().decompress(body, max_output_size=size)
            else:
                body = lz4.block.decompress(body, uncompressed_size=size)
        yield body


def read_place(path):
    """Return (all asset ids, sprite name -> list of parts)."""
    ids, sprites = set(), {}
    atlas = re.compile(rb'id = "rbxassetid://(\d+)",.{0,200}?data = "((?:[^"\\]|\\.)*)"', re.S)
    for body in chunks(path):
        ids.update(x.decode() for x in re.findall(rb'rbxassetid://(\d+)', body))
        for asset, rows in atlas.findall(body):
            for row in rows.decode().split('\\n'):
                f = row.split(' ')
                if len(f) < 5:
                    continue
                num = lambda i, default: int(f[i]) if len(f) > i else default
                x, y, w, h = map(int, f[1:5])
                sprites.setdefault(f[0], {})[num(6, 0)] = dict(
                    atlas=asset.decode(), box=(x, y, x + w, y + h),
                    at=(num(9, 0), num(8, 0)), full=(num(13, w), num(14, h)))
    return ids, sprites


def fetch(url, headers=None):
    for attempt in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=headers or {}), timeout=60) as r:
                body = r.read()
            return gzip.decompress(body) if body[:2] == b'\x1f\x8b' else body
        except urllib.error.HTTPError as e:
            if e.code == 401:
                sys.exit('The API key was rejected. Check the key and its legacy-asset permission.')
            if e.code != 429 and e.code < 500:
                return None
        except OSError:
            pass
        time.sleep(2 ** attempt)
    return None


def download(asset, key, folder):
    """Save an asset if it is an image. Already downloaded files are kept."""
    path = os.path.join(folder, asset + '.png')
    if os.path.exists(path):
        return True
    info = fetch(API + asset, {'x-api-key': key})
    location = json.loads(info).get('location') if info else None
    body = fetch(location) if location else None
    if not body or not (body.startswith(b'\x89PNG') or body.startswith(b'\xff\xd8')):
        return False  # audio, mesh, private asset, etc.
    with open(path, 'wb') as f:
        f.write(body)
    return True


def cut(sprites, raw, out):
    """Rebuild each sprite from its atlas parts."""
    cache, done = {}, 0
    for name, parts in sprites.items():
        first = next(iter(parts.values()))
        canvas = Image.new('RGBA', first['full'])
        for p in parts.values():
            if p['atlas'] not in cache:
                file = os.path.join(raw, p['atlas'] + '.png')
                cache[p['atlas']] = Image.open(file).convert('RGBA') if os.path.exists(file) else None
            if cache[p['atlas']] is None:
                break
            canvas.paste(cache[p['atlas']].crop(p['box']), p['at'])
        else:
            path = os.path.join(out, *[re.sub(r'[<>:"|?*\\]|^\.+$', '_', s) for s in name.split('/')]) + '.png'
            os.makedirs(os.path.dirname(path), exist_ok=True)
            canvas.save(path)
            done += 1
    return done


def patch(wiki, compendium, sprite_dir):
    """Embed the missing item and class icons into the compendium."""
    game = json.loads(re.search(r'const GAME=(\{.*\});?', open(wiki, encoding='utf-8').read()).group(1))
    wanted = {i['name']: i.get('sprite') for i in game['items']}
    wanted.update({'Skill ' + c[0]: c[3] for c in game['classes']})
    wanted.update(SKILL_ICONS)
    icons = {}
    for name, sprite in wanted.items():
        path = os.path.join(sprite_dir, *(sprite or '').split('/')) + '.png'
        if sprite and os.path.exists(path):
            with open(path, 'rb') as f:
                icons[name + '.png'] = 'data:image/png;base64,' + base64.b64encode(f.read()).decode()
    html = open(compendium, encoding='utf-8').read()
    marker = 'window.__wikiImage='
    if marker not in html:
        sys.exit('This does not look like the compendium file.')
    # Images the compendium already has win over the new ones.
    code = f'for(const[k,v]of Object.entries({json.dumps(icons)}))capturedImages[k]??=v;\n'
    with open(compendium, 'w', encoding='utf-8') as f:
        f.write(html.replace(marker, code + marker, 1))
    print(f'Offered {len(icons)} icons to {compendium}')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('place')
    ap.add_argument('--out', default='roblox_sprites')
    ap.add_argument('--wiki', help='F.I.S.H. index.html (needed with --patch)')
    ap.add_argument('--patch', help='compendio.html to add icons to')
    args = ap.parse_args()
    if args.patch and not args.wiki:
        ap.error('--patch needs --wiki')
    key = os.environ.get('ROBLOX_API_KEY') or sys.exit('Set ROBLOX_API_KEY first (see --help).')
    raw, out = os.path.join(args.out, 'raw'), os.path.join(args.out, 'sprites')
    os.makedirs(raw, exist_ok=True)
    ids, sprites = read_place(args.place)
    print(f'{len(ids)} asset ids, {len(sprites)} atlas sprites')
    images = 0
    for n, asset in enumerate(sorted(ids), 1):
        images += download(asset, key, raw)
        print(f'\r{n}/{len(ids)} checked, {images} images', end='', flush=True)
    print(f'\n{cut(sprites, raw, out)} sprites saved in {out}')
    if args.patch:
        patch(args.wiki, args.patch, out)


if __name__ == '__main__':
    main()
