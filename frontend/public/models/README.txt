Taikisha India XR Plant Interior 3D Model (Drop-In Folder)
==========================================================

Place your custom Draco-compressed or standard glTF binary model here:

  plant-interior.glb

How XrInterior3D.vue handles it:
- Automatically checks for `${import.meta.env.BASE_URL}models/plant-interior.glb`
- Decodes compressed meshes locally using `public/draco/` WASM decoders (zero external CDNs)
- If `plant-interior.glb` is not present, cleanly renders the built-in procedural
  Three.js industrial interior factory hall with zero console errors.
