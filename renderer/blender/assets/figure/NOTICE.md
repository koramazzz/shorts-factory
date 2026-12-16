# body.npz: the figure's body

`body.npz` is baked from the MakeHuman assets by `renderer/blender/tools/bake_figure.py`:

- Source: MakeHuman, https://github.com/makehumancommunity/makehuman, folder `makehuman/data`,
  commit `a8bc2d54ff0ac92e78ff71431b1023eda42bf482`.
- Files used: `3dobjs/base.obj` (the base mesh's `body` group), the macro targets in
  `targets/macrodetails` (young adult male; muscle, weight, height and proportion sliders as in
  the tool's CFG), `rigs/default.mhskel` (the default skeleton) and `rigs/default_weights.mhw`
  (its vertex weights).
- Licence: CC0 1.0 Universal (MakeHuman's LICENSE.md, section C, "The license for the bundled
  assets": the base mesh, targets and rigs are released under CC0; full text in its
  LICENSE.ASSETS.md). No attribution is required; it is recorded here so the data can be traced.

What the bake changed: the targets applied, the mesh turned to Blender axes and scaled to a
height of 1, sculpted smooth (look B), face, toe and helper bones folded into their parents, and
the result stored as arrays (vertices, faces, regions, weights, bones). No MakeHuman program code
is included; the bake tool is this project's own.
