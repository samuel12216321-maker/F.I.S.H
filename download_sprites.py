#!/usr/bin/env python3
"""Download every sprite used by a Roblox place file and cut the atlases into single PNGs.

Install:  pip install pillow lz4 zstandard
API key:  create.roblox.com > Open Cloud > API keys, add the "legacy-asset" API with
          the "manage" operation, then set it as the ROBLOX_API_KEY environment variable.
Run:      python download_sprites.py place.rbxl
Icons:    python download_sprites.py place.rbxl --wiki index.html --patch compendio.html
"""
import argparse, base64, gzip, io, json, os, re, struct, sys, time, urllib.error, urllib.request
import lz4.block, zstandard
from PIL import Image

API = 'https://apis.roblox.com/asset-delivery-api/v1/assetId/'

# Images the compendium lacks. Value: sprite name, 'sprite|w|h' (first frame of a sheet)
# or '@assetid|x|y|w|h' (region of a downloaded image).
ICONS = json.loads('''{"Skill Still Point":"abs_icon/still_point","Skill Accelerate":"item_weapon_calamity/adamantiteparticleaccelerator","Skill Afterimage Edge":"item_weapon_catalyst/scytheoftheabandonedgod","Skill The Eternal Return":"aion_icon/eternal_return","Skill Ouroboros":"aion_icon/ouroboros","Skill Thousand Hours":"aion_icon/thousand_hours","Skill Apotheosis":"prim_icon/apotheosis","Skill Arrow Rain":"item_weapon_calamity/monsoon","Skill Backstab":"item_weapon_calamity/cobaltkunai","Skill Bind Pigron":"item_weapon_spirit/pigronstaffitem","Skill Bind Stingwing":"item_weapon_calamity/witherblossomsstaff","Skill Binding Court":"item_weapon_fargo/darktome","Skill Black Tribunal":"item_weapon_calamity/augurofthevoid","Skill Blade Cyclone":"item_weapon_calamity/glaive","Skill Blood Edict":"prim_icon/blood_edict","Skill Brace":"item_accessory/item_3810_squire_shield","Skill Bramble Ward":"life_icon/bramble_ward","Skill Bunker Buster":"item_weapon_calamity/scorchedearth","Skill Called Shot":"item_weapon/sniper_rifle","Skill Catalyst":"skill_philo/catalyst","Skill Choir":"abs_icon/choir","Skill Citadel's Verdict":"item_weapon_calamity/greatswordofjudgement","Skill Closed Circuit":"item_weapon_other/item_3570_lunar_flare_book","Skill Crimson Genesis":"prim_icon/crimson_genesis","Skill Crimson Requiem":"prim_icon/crimson_requiem","Skill Cross Sentence":"item_weapon/true_nights_edge","Skill Crown of Briars":"life_icon/crown_of_briars","Skill Death Mark":"item_weapon_calamity/shinobiblade","Skill Decree of Iron":"item_weapon/enchanted_sword_banner","Skill Devour":"prim_icon/devour","Skill Kneel":"item_armor/item_264_gold_crown","Skill Draw Cut":"item_weapon/katana","Skill Echo of Tomorrow":"item_weapon_thorium/aeonstaff","Skill Last Light":"item_weapon_calamity/cosmickunai","Skill Elsewhere":"abs_icon/elsewhere","Skill End of Time":"item_weapon_calamity/mawofinfinity","Skill Envoy's Ambush":"item_weapon_calamity/cosmickunai","Skill Event Horizon":"prim_icon/event_horizon","Skill Everbloom":"life_icon/everbloom","Skill Fan Fire":"item_weapon_other/item_95_flintlock_pistol","Skill Fault Line":"item_weapon_other/item_121_fiery_greatsword","Skill Final Measure":"item_weapon/terra_blade","Skill Firmament Sundered":"abs_icon/firmament","Skill Throne of Eyes":"abs_icon/fold","Skill Gale Shot":"item_weapon_calamity/alluvion","Skill Garden of Ages":"life_icon/garden_of_ages","Skill Magnum Opus":"skill_philo/magnum_opus","Skill Grandfather Clause":"item_armor/item_5051_timeless_traveler_hood","Skill Heart of Yggdrasil":"life_icon/heart_of_yggdrasil","Skill Herald":"abs_icon/herald","Skill High Noon":"item_weapon_calamity/onyxia","Skill Ceaseless Void":"item_weapon_calamity/voidconcentrationstaff","Skill Infinite Recursion":"item_weapon_calamity/infinity","Skill Iron Covenant":"item_accessory/item_3998_hero_shield","Skill Ironbound":"item_accessory/item_6183_silver_shield","Skill Kindle":"life_icon/kindle","Skill Lantern Procession":"life_icon/lantern_procession","Skill Lattice":"item_weapon_thorium/prismstaff","Skill Legion of Light":"item_weapon_calamity/greatswordofjudgement","Skill Lesser Pantheon":"abs_icon/lesser_pantheon","Skill Let There Be Light":"item_weapon_fargo/prismaregalia","Skill Loop":"item_accessory/item_6162_ouroboros_ring","Skill Lunar Sovereign":"item_weapon/moonlord_turret_staff","Skill Matriarch's Descent":"item_weapon_calamity/sandstreamscepter","Skill Mercy Stroke":"item_weapon/muramasa","Skill Solve et Coagula":"skill_philo/solve","Skill Millennium":"item_weapon_calamity/entropysvigil","Skill Wingstorm":"abs_icon/mirror_law","Skill Mouth of the Abyss":"prim_icon/mouth_of_the_abyss","Skill Night Flurry":"item_weapon_other/item_3054_shadow_flame_knife","Skill Null Field":"prim_icon/null_field","Skill Black Sun":"omni_icon/black_sun","Skill Bloom":"omni_icon/bloom","Skill Chain Ruin":"omni_icon/chain_ruin","Skill Thousand Circles":"omni_icon/thousand_circles","Skill Excalibur":"omni_icon/collision","Skill Circle Lance":"omni_icon/circle_lance","Skill Petal Storm":"omni_icon/petal_storm","Skill Sever":"omni_icon/sever","Skill Sunfall":"omni_icon/sunfall","Skill Ten Thousand Petals":"omni_icon/ten_thousand","Skill Butterfly Veil":"omni_icon/butterfly_veil","Skill Wings of Requiem":"omni_icon/wings_requiem","Skill Pantheon":"abs_icon/pantheon","Skill Pearl Strike":"item_material/item_5340_galaxy_pearl","Skill Platonic Rain":"item_weapon/last_prism","Skill Razor Gale":"item_weapon_calamity/equanimity","Skill Relay Convergence":"item_weapon/spectre_staff","Skill Rending Arc":"item_weapon/breaker_blade","Skill Resonance Needle":"item_weapon_calamity/crystalpiercer","Skill Ricochet Round":"item_weapon_other/item_219_phoenix_blaster","Skill Rocket Barrage":"item_weapon_other/item_759_rocket_launcher","Skill Rootbind":"life_icon/rootbind","Skill Sanguine Throne":"prim_icon/sanguine_throne","Skill Sap Surge":"life_icon/sap_surge","Skill Scatter Shell":"item_weapon_other/item_758_grenade_launcher","Skill Severed Moment":"item_weapon_calamity/theoldreaper","Skill Shieldcrack":"item_weapon_calamity/bonebreaker","Skill Siegefall":"item_weapon_calamity/handheldtank","Skill Sky-Coil":"item_weapon_calamity/voidragon","Skill Sky Lance":"item_weapon_calamity/starnightlance","Skill Skyseam":"abs_icon/skyseam","Skill Soul Tithe":"item_weapon_calamity/soulharvester","Skill Splitting Arrow":"item_weapon_calamity/galeforce","Skill Starwyrm":"item_weapon/stardust_dragon_staff","Skill Stellar Ignition":"prim_icon/stellar_ignition","Skill Stingwing Legion":"item_weapon_calamity/voidconcentrationstaff","Skill Swarm Call":"item_weapon_thorium/witherstaff","Skill Sword Rain":"item_weapon/star_wrath","Skill The First Dawn":"prim_icon/the_first_dawn","Skill Eye of the Storm":"item_weapon_calamity/celestus","Skill The Thousand Lanterns":"life_icon/thousand_lanterns","Skill Thousand Seconds":"item_weapon_calamity/celestialreaper","Skill A Thousand Worlds":"abs_icon/thousand_worlds","Skill Coronation":"item_armor/item_4323_star_princess_crown","Skill Thunderhead Volley":"item_weapon_calamity/heavenlygale","Skill Quicksilver":"skill_philo/quicksilver","Skill Unmake":"item_weapon_calamity/prismaticbreaker","Skill Unmaking":"prim_icon/unmaking","Skill Wall of Thorns":"life_icon/wall_of_thorns","Skill Ward Lantern":"life_icon/ward_lantern","Skill Whirling Edge":"proj_vanilla/proj_33_thorn_chakram","Skill Wither":"item_weapon_calamity/shiftingsands","Skill Worldsunder":"abs_icon/worldsunder","Skill Writ of Reprisal":"item_weapon_calamity/eldritchtome","Skill Wyrmscale":"item_weapon_spirit/bladeofthedragon","Skill Zero Hour":"item_weapon_hunt/hunt_scytheoftheoldgod","Skill Zero-Point Accord":"item_weapon_thorium/shadowflamestaff","Skill GOD MODE":"gm_icon/god_mode","Boss Golem":"boss_vanilla/golem|186|174","Boss Astrum Aureus":"up_campaign/astrum_aureus|426|374","Boss Duke Fishron":"boss_vanilla/duke_fishron|202|162","Boss The Plaguebringer Goliath":"boss_po2/plaguebringer|133|127","Boss Ravager":"boss_po2/ravager|312|229","Boss Empress of Light":"boss_vanilla/hallow_boss|166|176","Boss Astrageldon":"boss_catalyst_mod/astrageldon|174|118","Boss Lunatic Cultist":"boss_vanilla/cultist_boss|46|64","Boss Astrum Deus":"up_campaign/deus_head|80|80","Boss Moon Lord":"boss_vanilla/moon_lord_head_eyed|191|268","Boss Profaned Guardian":"boss_po2/pg_commander|228|186","Boss The Dragonfolly":"up_campaign/dragonfolly|222|196","Boss Providence":"boss_po2/providence|354|280","Boss Ceaseless Void":"item_weapon_calamity/voidconcentrationstaff","Boss Storm Weaver":"up_campaign/weaver_head|82|88","Boss Signus":"boss_calamity/signus|176|196","Boss Polterghast":"boss_po2/polterghast|90|150","Boss The Old Duke":"boss_calamity/old_duke|206|154","Boss The Devourer of Gods":"boss_po2/dog_head|120|120","Boss Yharon":"boss_calamity/yharon|440|354","Boss Thanatos":"boss_campaign/thanatos_head|52|87","Boss Supreme Witch, Calamitas":"boss_po2/scal|60|62","Boss Goozma":"up_campaign/goozma|222|322","Boss Avatar of Emptiness":"up_campaign/avatar|300|312","Foe Angry Nimbus":"mob_vanilla/angry_nimbus|48|42","Foe Flying Fish":"mob_vanilla/flying_fish|40|32","Foe Pumpking":"boss_vanilla/pumpking|102|114","Foe Rain Slime":"mob_vanilla/ice_slime|32|26","Foe Raincoat Zombie":"mob_vanilla/zombie_raincoat|34|48","Foe The Toll Collector":"mob_vanilla/zombie_raincoat|34|48","Foe Umbrella Slime":"mob_vanilla/umbrella_slime|48|60","Foe Ancient Archer":"mob_thorium_mod/ancient_archer|58|64","Foe Ancient Phalanx":"mob_thorium_mod/ancient_phalanx|48|64","Foe Aqueduct Golem":"mob_thorium_mod/earthen_golem|48|56","Foe Dune Asp":"mob_vanilla/flying_snake|64|62","Foe Dune Beetle":"mob_vanilla/cochineal_beetle|34|24","Foe Milepost Sentry":"mob_vanilla/skeleton|40|56","Foe Scarab Swarm":"boss_spirit_classic/scarab|20|16","Foe Vulture Matriarch":"mob_spirit_classic/vulture_matriarch|160|78","Foe Chest Zombie":"mob_spirit_classic/chest_zombie|140|80","Foe Demon Eye":"mob_vanilla/demon_eye|38|24","Foe Green Eye":"mob_vanilla/green_eye|36|24","Foe Horrible Hog":"mob_calamity/horrible_hog|86|44","Foe Pincushion Zombie":"mob_vanilla/pincushion_zombie|34|48","Foe Shambler":"mob_vanilla/female_zombie|34|52","Foe Wandering Eye":"mob_vanilla/wandering_eye|56|44","Foe Werewolf":"mob_vanilla/werewolf|40|56","Foe Zombie":"mob_vanilla/bald_zombie|34|42","Foe Cnidrion":"mob_calamity/cnidrion|192|112","Foe Anomura Fungus":"mob_vanilla/anomura_fungus|54|42","Foe Cavern Bandit":"mob_spirit_classic/cavern_bandit|122|62","Foe Fungi Bulb":"mob_vanilla/fungi_bulb|28|32","Foe Fungo Fish":"mob_vanilla/fungo_fish|34|43","Foe Mushi Ladybug":"mob_vanilla/mushi_ladybug|46|38","Foe Mushroom Zombie":"mob_vanilla/zombie_mushroom|42|46","Foe Spore Zombie":"mob_vanilla/zombie_mushroom_hat|38|52","Foe Wall Creeper":"mob_vanilla/wall_creeper|70|30","Foe Moss Hornet":"mob_vanilla/moss_hornet|48|47","Foe Shelled Elder":"mob_spirit_classic/shelled_elder|120|100","Foe Slimed Zombie":"mob_vanilla/slimed_zombie|34|48","Foe Twiggy Zombie":"mob_vanilla/twiggy_zombie|34|48","Foe Walking Goldfish":"mob_vanilla/goldfish_walker|25|30","Foe Hadarian":"mob_calamity/hadarian|82|78","Foe Sandviper":"mob_starlight_river/snake|66|64","Foe Clinger":"mob_vanilla/clinger|62|42","Foe Corrupt Penguin":"mob_vanilla/corrupt_penguin|28|42","Foe Corrupt Pigron":"mob_vanilla/pigron_corruption|90|66","Foe Dweller":"mob_starlight_river/dweller_tops|82|84","Foe Floaty Gross":"mob_vanilla/floaty_gross|34|88","Foe Slimer":"mob_vanilla/slimer|90|42","Foe The Starved":"mob_thorium_mod/the_starved|126|82","Foe Blood Crawler":"mob_vanilla/blood_crawler|72|34","Foe Blood Feeder":"mob_vanilla/blood_feeder|36|30","Foe Blood Jelly":"mob_vanilla/blood_jelly|50|56","Foe Crimera":"mob_vanilla/crimera|42|80","Foe Crimslime":"mob_vanilla/crimslime|44|34","Foe Crimson Axe":"mob_vanilla/crimson_axe|68|66","Foe Crimson Pigron":"mob_vanilla/pigron_crimson|90|66","Foe Face Monster":"mob_vanilla/face_monster|34|66","Foe Frozen Zombie":"mob_vanilla/zombie_eskimo|34|48","Foe Ice Bat":"mob_vanilla/ice_bat|52|48","Foe Ice Tortoise":"mob_vanilla/ice_tortoise|72|48","Foe Icy Merman":"mob_vanilla/icy_merman|60|60","Foe Penguin":"mob_vanilla/penguin_black|28|42","Foe Snow Flinx":"mob_vanilla/snow_flinx|34|36","Foe Spiked Ice Slime":"mob_vanilla/spiked_ice_slime|48|32","Foe Angry Bones":"mob_vanilla/skeleton|40|56","Foe Headache Bones":"mob_vanilla/headache_skeleton|40|56","Foe Misassembled Skeleton":"mob_vanilla/misassembled_skeleton|40|56","Foe Nymph":"mob_vanilla/nymph|38|56","Foe Pantless Skeleton":"mob_vanilla/pantless_skeleton|40|56","Foe Rune Caster":"mob_vanilla/rune_wizard|40|70","Foe Undead Viking":"mob_vanilla/undead_viking|40|62","Foe Armored Viking":"mob_vanilla/armored_viking|40|62","Foe Rimehound":"mob_calamity/rimehound|106|58","Foe Snow Ball":"mob_thorium_mod/snow_ball|86|86","Foe Wolf":"mob_vanilla/wolf|90|52","Foe Herpling":"mob_vanilla/herpling|70|46","Foe Chaotic Puffer":"mob_calamity/chaotic_puffer|78|78","Foe Fire Imp":"mob_vanilla/fire_imp|54|56","Foe Lava Bat":"mob_vanilla/lavabat|52|48","Foe Reaper":"item_food/item_29_life_crystal","Foe Red Devil":"mob_vanilla/red_devil|104|100","Foe The Hungry":"mob_vanilla/the_hungry|44|38","Foe The Hungry II":"mob_vanilla/the_hungry_ii|110|50","Foe Chaos Elemental":"mob_vanilla/chaos_elemental|38|48","Foe Illuminant Bat":"mob_vanilla/illuminant_bat|44|32","Foe Rainbow Slime":"mob_vanilla/rainbow_slime|74|52","Foe Mister Stabby":"mob_vanilla/mister_stabby|70|58","Foe Snow Balla":"mob_vanilla/snow_balla|56|58","Foe Snowman Gangsta":"mob_vanilla/snowman_gangsta|64|58","Foe Androomba":"mob_calamity/androomba|58|56","Foe Eyezor":"mob_vanilla/eyezor|34|48","Foe Goblin Archer":"mob_vanilla/goblin_archer|56|56","Foe Possessed Armor":"mob_vanilla/possessed_armor|40|56","Foe Probe":"mob_vanilla/probe|32|32","Foe Scrap Goblin":"mob_vanilla/goblin_peon|40|56","Foe Giant Clam":"mob_calamity/giant_clam|226|136","Foe Jellyfish":"mob_vanilla/green_jellyfish|56|46","Foe Squid":"mob_vanilla/squid|40|44","Foe Swamp Thing":"mob_vanilla/swamp_thing|40|50","Foe Toxic Sludge":"mob_vanilla/toxic_sludge|60|36","Foe Trasher":"mob_calamity/trasher|156|40","Foe Cataract Eye":"mob_vanilla/cataract_eye|38|24","Foe Clown":"mob_vanilla/clown|84|126","Foe Purple Eye":"mob_vanilla/purple_eye|36|24","Foe Sleepy Eye":"mob_vanilla/sleepy_eye|38|24","Foe Swamp Zombie":"mob_vanilla/swamp_zombie|34|48","Foe Cursed Summon Demon":"mob_calamity/calamitas_enchant_demon|88|104","Foe Meteor Head":"mob_vanilla/meteor_head|26|28","Foe Frankenstein":"mob_vanilla/frankenstein|40|56","Foe Skeleton Archer":"mob_vanilla/skeleton_archer|60|60","Foe Lecherous Orb":"mob_calamity/lecherous_orb|64|90","Foe Arapaima":"mob_vanilla/arapaima|84|28","Foe Giant Tortoise":"mob_vanilla/giant_tortoise|72|48","Foe Hornet":"mob_vanilla/hornet_stingy|48|40","Foe Leafy Hornet":"mob_vanilla/hornet_leafy|44|48","Foe Spiked Jungle Slime":"mob_vanilla/spiked_jungle_slime|40|32","Foe Anthozoan Crab":"mob_calamity/anthozoan_crab|56|42","Foe Crossbower":"mob_vanilla/pirate_crossbower|60|60","Foe Pirate Captain":"mob_vanilla/pirate_captain|60|60","Foe Pirate Deckhand":"mob_vanilla/pirate_deckhand|40|56","Foe Sea Snail":"mob_vanilla/sea_snail|46|28","Foe Derpling":"mob_vanilla/derpling|76|76","Foe Flying Snake":"mob_vanilla/flying_snake|64|62","Foe Lihzahrd":"mob_vanilla/lihzahrd|40|56","Foe Lihzahrd Crawler":"mob_vanilla/lihzahrd_crawler|66|50","Foe Aries":"mob_calamity/aries|66|64","Foe Cyan Beetle":"mob_vanilla/cyan_beetle|34|22","Foe Mantis":"mob_calamity/mantis|140|80","Foe Giant Squid":"mob_calamity/giant_squid|62|226","Foe Mangrove Defender":"mob_spirit_classic/mangrove_defender|150|98","Foe Mirage Jelly":"mob_calamity/mirage_jelly|78|170","Foe Parrot":"mob_vanilla/parrot|44|44","Foe Pirate Corsair":"mob_vanilla/pirate_corsair|60|56","Foe Pirate Deadeye":"mob_vanilla/pirate_deadeye|60|60","Foe Fatty Hornet":"mob_vanilla/hornet_fatty|46|40","Foe Spiky Hornet":"mob_vanilla/hornet_spikey|46|42","Foe Earth Elemental":"mob_calamity/earth_elemental|246|240","Foe Divine Swine":"mob_calamity/divine_swine|70|90","Foe Gastropod":"mob_vanilla/gastropod|48|42","Foe Hallowed Pigron":"mob_vanilla/pigron_hallow|90|66","Foe Illuminant Slime":"mob_vanilla/illuminant_slime|32|26","Foe Dilated Eye":"mob_vanilla/dialated_eye|38|24","Foe Nova":"mob_calamity/nova|114|74","Foe Lost Child":"mob_vanilla/lost_girl|20|46","Foe True Eye of Cthulhu":"boss_vanilla/moon_lord_free_eye|78|120","Foe Scorn Eater":"mob_calamity/scorn_eater|188|152","Foe Vampire":"mob_vanilla/vampire|40|56","Foe Void Elemental":"mob_vanilla/ice_elemental|22|54","Foe Vampire Bat":"mob_vanilla/vampire_bat|52|48","Foe Devil Fish":"mob_calamity/devil_fish|136|62","Foe Eidolist":"mob_calamity/eidolist|64|108","Foe Mauler":"mob_calamity/mauler|204|106","Foe Reaper Shark":"mob_calamity/reaper_shark|304|160","Foe Coils (aquaticscourge_coils)":"up_campaign/aquatic_body|86|54","Foe Tail (aquaticscourge_tailp)":"up_campaign/aquatic_tail|42|50","Foe Coils (astrumdeus_coils)":"up_campaign/deus_body|70|60","Foe Tail (astrumdeus_tailp)":"up_campaign/deus_tail|58|72","Foe Cataclysm":"boss_po2/cataclysm|116|146","Foe Catastrophe":"boss_po2/catastrophe|120|162","Foe Ancient Cultist":"boss_vanilla/cultist_boss_clone|46|64","Foe Coils (destroyer_coils)":"boss_vanilla/the_destroyer_body|50|104","Foe Tail (destroyer_tailp)":"boss_vanilla/the_destroyer_tail|50|102","Foe Coils (devourer_coils)":"up_campaign/dog_body|90|60","Foe Tail (devourer_tailp)":"up_campaign/dog_tail|82|76","Foe Coils":"boss_vanilla/eaterof_worlds_body|46|90","Foe Tail (eaterofworlds_tailp)":"boss_vanilla/eaterof_worlds_tail|46|90","Foe Golem Head":"boss_vanilla/golem_head_free|112|138","Foe The Leviathan":"boss_po2/leviathan|505|242","Foe Moon Lord's Hand":"boss_vanilla/moon_lord_hand_eyed|246|272","Foe Guardian Defender":"boss_po2/pg_defender|228|164","Foe Guardian Healer":"boss_po2/pg_healer|228|164","Foe Prime Cannon":"mob_vanilla/prime_cannon|38|76","Foe Prime Saw":"mob_vanilla/prime_saw|38|78","Foe Supreme Cataclysm":"boss_po2/supreme_cataclysm|105|103","Foe Supreme Catastrophe":"boss_po2/supreme_catastrophe|199|114","Foe Coils (scourge_coils)":"boss_campaign/scourge_body|79|58","Foe Tail":"boss_campaign/scourge_tail|79|58","Foe Skeletal Hand":"boss_vanilla/skeletron_hand|58|78","Foe Crimulan Paladin":"boss_calamity/crimulan_paladin|174|120","Foe Coils (stormweaver_coils)":"up_campaign/weaver_body|62|48","Foe Tail (stormweaver_tailp)":"up_campaign/weaver_tail|46|92","Foe Plating":"boss_campaign/thanatos_body1|74|49","Foe Tail (thanatos_tail)":"boss_campaign/thanatos_tail|42|59","Foe Spazmatism":"boss_vanilla/spazmatism|110|200","Foe Wall Eye":"boss_vanilla/wallof_flesh_eye|130|106","The Omega":"omni/omega","Pet Saintly Ooze":"@83281108658056|566|542|36|38","Pet Shallows Bell":"@83281108658056|688|688|32|54","Pet Shardwisp":"@83281108658056|530|0|34|68","Pet Tidewraith":"@83281108658056|54|0|38|58","Pet Cinderwing":"@83281108658056|688|462|32|28","Pet Cloud Whelp":"@83281108658056|610|0|76|46","Pet Gumdrop Ooze":"@83281108658056|736|884|40|28","Pet Rimewing":"@83281108658056|566|772|38|28","Pet Russet Kit":"@83281108658056|736|442|64|40","Pet Sickle Mantis":"@83281108658056|258|0|50|46","Pet Snapfin":"@83281108658056|866|0|78|40","Pet Bristlepuff":"@107321761410520|222|0|48|42","Pet Coralsteed":"@107321761410520|96|0|30|54","Pet Deephop":"@83281108658056|480|590|40|40","Pet Frostfeather":"@107321761410520|128|0|44|50","Pet Musk Bandit":"@107321761410520|174|0|46|32","Pet Pilgrim Tortoise":"@83281108658056|206|650|44|46","Pet Shellsage":"@83281108658056|610|508|54|40","Pet Duskwhisker":"@83281108658056|0|0|52|46","Pet Gnawbit":"@83281108658056|258|646|40|42","Pet Nimbit":"@83281108658056|94|842|40|42","Pet Pecklet":"@83281108658056|530|546|34|28","Pet Scarfling":"@83281108658056|142|750|32|42","Pet Suds":"@83281108658056|736|0|64|40","Pet Tangle Tabby":"@83281108658056|480|0|48|42"}''')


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


def icon_png(spec, sprite_dir):
    """Return the PNG bytes for an icon spec, or None if its source is missing."""
    name, *box = spec.split('|')
    if name.startswith('@'):
        path = os.path.join(os.path.dirname(sprite_dir), 'raw', name[1:] + '.png')
    else:
        path = os.path.join(sprite_dir, *name.split('/')) + '.png'
    if not os.path.exists(path):
        return None
    image = Image.open(path).convert('RGBA')
    if name.startswith('@'):
        x, y, w, h = map(int, box)
        image = image.crop((x, y, x + w, y + h))
    elif box:
        w = image.width if box[0] == 'nil' else int(box[0])
        image = image.crop((0, 0, w, int(box[1])))
    buf = io.BytesIO()
    image.save(buf, 'PNG')
    return buf.getvalue()


def patch(wiki, compendium, sprite_dir):
    """Embed the missing item and class icons into the compendium."""
    game = json.loads(re.search(r'const GAME=(\{.*\});?', open(wiki, encoding='utf-8').read()).group(1))
    wanted = {i['name']: i.get('sprite') for i in game['items']}
    wanted.update({'Skill ' + c[0]: c[3] for c in game['classes']})
    wanted.update(ICONS)
    icons = {}
    for name, sprite in wanted.items():
        body = icon_png(sprite, sprite_dir) if sprite else None
        if body:
            icons[name + '.png'] = 'data:image/png;base64,' + base64.b64encode(body).decode()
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
