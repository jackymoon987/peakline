# Model credits

`rider.glb` is built from the mannequin in the **Universal Animation Library (Standard)** by
[Quaternius](https://quaternius.com), licensed **CC0 1.0** (public domain). Source used: the glTF
export mirrored at github.com/J-Ponzo/gltf-universal-animation-library.

`tools/make-rider.py` converts it: drops the animations, splits the body into clothing regions
(jacket, pants, boots, gloves, face mask) by skin weights and puffs the clothing out. The game
dresses it (colours, helmet, goggles, backpack) and poses it in code.
