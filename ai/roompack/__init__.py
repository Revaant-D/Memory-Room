"""The room package (docs/sprint/CONTRACT.md): write it, check it, build it.

- `shellglb`: writes `shell.glb` (one named node per surface or box, a
  non-metallic material and normals on every mesh, plain glTF 2.0 binary).
- `poses`: small pose helpers (look-at, row-major lists, the determinant check).
- `check`: validates any package folder against the contract
  (`python -m roompack.check <folder>`).
"""

CONTRACT = "room-package/1"
