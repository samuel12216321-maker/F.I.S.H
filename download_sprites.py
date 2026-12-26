"""Download the game's sprite atlases into ./sprites, next to index.html."""
import json
import os
import time
import urllib.request

ASSET_IDS = [70596504254247, 71857254699580, 71943453244793, 72540725858816, 72847964658674, 77543534040533, 80239494731697, 80808396201930, 80808482907940, 86484129505694, 87362314801173, 88760708735258, 90443440410697, 90533719343414, 91027116549682, 91233210301283, 91788606454415, 96318487369643, 96447087589589, 101245864847052, 103649513941811, 105038150701537, 107773872532985, 108246477630224, 112195972332161, 112200651269207, 113740309860828, 114787217422731, 115966891266931, 116723093232487, 116989779948750, 117411012979925, 117590222522882, 118129180197254, 118483521663280, 122692218955230, 123035052630120, 123882016680848, 124906289347511, 126375817120962, 126451975216287, 127061749499985, 128668099732627, 129231006915126, 129697370643545, 130564274901151, 131646545535589, 131957366306584, 132073767818511, 134948736887483, 137208506572142]
API = "https://thumbnails.roblox.com/v1/assets?size=700x700&format=Png&assetIds="


def fetch(url):
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read()


def main():
    folder = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sprites")
    os.makedirs(folder, exist_ok=True)
    pending = [i for i in ASSET_IDS if not os.path.exists(os.path.join(folder, f"{i}.png"))]
    for attempt in range(3):
        for start in range(0, len(pending), 20):
            batch = ",".join(map(str, pending[start:start + 20]))
            try:
                for entry in json.loads(fetch(API + batch))["data"]:
                    if entry["state"] == "Completed":
                        with open(os.path.join(folder, f"{entry['targetId']}.png"), "wb") as file:
                            file.write(fetch(entry["imageUrl"]))
            except Exception as error:
                print("Request failed:", error)
        pending = [i for i in pending if not os.path.exists(os.path.join(folder, f"{i}.png"))]
        if not pending:
            break
        time.sleep(5)
    print(f"Done. {len(ASSET_IDS) - len(pending)} of {len(ASSET_IDS)} images saved.")
    if pending:
        print("Missing:", pending)


if __name__ == "__main__":
    main()
