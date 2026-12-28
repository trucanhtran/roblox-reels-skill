// node still.mjs Id:frame:out.jpg[:scale] ...   one bundle, many stills
import { bundle } from "@remotion/bundler"; import { renderStill, selectComposition } from "@remotion/renderer"; import path from "path";
const serveUrl = await bundle({ entryPoint: path.resolve("src/index.ts") }), chromiumOptions = { gl: "angle" };
await Promise.all(process.argv.slice(2).map(async (a) => { const [id, frame, output, scale = "1"] = a.split(":"); const composition = await selectComposition({ serveUrl, id, chromiumOptions }); await renderStill({ serveUrl, composition, frame: +frame, output, imageFormat: "jpeg", jpegQuality: 90, scale: +scale, chromiumOptions }); }));
