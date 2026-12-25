# The map

Only needed if you want to change the street plan or the light. The finished files are already in `public/data` and `public/textures`.

Run these from the project folder, in this order:

```bash
pip install numpy numba scipy shapely mapbox_earcut pillow pyarrow
python3 tools/city/fetch.py osm            # download the map (open data)
python3 tools/city/prepare.py osm          # streets, buildings, pavements -> public/data
python3 tools/city/footbridges.py          # open the river under the two footbridges
python3 tools/city/clear_landmarks.py      # make room for the hand-made landmarks
npx tsx tools/city/lights.ts               # list every lamp, window and fairy light
python3 tools/city/bake_light.py           # add them up into the light volume
```

Moved a tree, a stall or a string of lights? Only the last two are needed; they take about ten seconds.
