// NASA's models are packed with Draco, which this Blender can't open: node fleet_undraco.mjs in.glb out.glb (in a folder with @gltf-transform and draco3d)
import { createRequire } from 'node:module'; import { pathToFileURL } from 'node:url';
const need = createRequire(`${process.cwd()}/`); const get = (n) => import(pathToFileURL(need.resolve(n)).href);
const { NodeIO } = await get('@gltf-transform/core'); const { ALL_EXTENSIONS } = await get('@gltf-transform/extensions'); const draco = need('draco3d');
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'draco3d.decoder': await draco.createDecoderModule() });
const doc = await io.read(process.argv[2]); for (const e of doc.getRoot().listExtensionsUsed()) if (/draco/.test(e.extensionName)) e.dispose();
await io.write(process.argv[3], doc);
