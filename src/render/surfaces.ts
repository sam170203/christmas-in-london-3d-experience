import * as THREE from 'three'
/** Decode a packed webp strip without alpha premultiplication and turn it into a mip-mapped texture array. */
export async function pixels(url: string): Promise<{ data: Uint8Array; w: number; h: number }> {
  const bmp = await createImageBitmap(await (await fetch(url)).blob(), { premultiplyAlpha: 'none', colorSpaceConversion: 'none' })
  const c = document.createElement('canvas'); c.width = c.height = 1
  const gl = c.getContext('webgl2', { premultipliedAlpha: false })!
  const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, bmp)
  gl.bindFramebuffer(gl.FRAMEBUFFER, gl.createFramebuffer()); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0)
  const data = new Uint8Array(bmp.width * bmp.height * 4); gl.readPixels(0, 0, bmp.width, bmp.height, gl.RGBA, gl.UNSIGNED_BYTE, data)
  gl.getExtension('WEBGL_lose_context')?.loseContext()
  const r = { data, w: bmp.width, h: bmp.height }; bmp.close(); return r
}
export async function loadStripArray(url: string, srgb: boolean, layerH?: number, aniso = 8, repeat = true): Promise<THREE.DataArrayTexture> {
  const { data, w, h } = await pixels(url), lh = layerH ?? w
  const t = new THREE.DataArrayTexture(data, w, lh, h / lh)
  t.format = THREE.RGBAFormat; t.type = THREE.UnsignedByteType; t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace
  t.wrapS = t.wrapT = repeat ? THREE.RepeatWrapping : THREE.ClampToEdgeWrapping; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.generateMipmaps = true; t.anisotropy = aniso; t.needsUpdate = true
  return t
}
/** Stack several equally sized images into one array texture. */
export async function loadImageArray(urls: string[], srgb: boolean): Promise<THREE.DataArrayTexture> {
  const px = await Promise.all(urls.map(pixels)), { w, h } = px[0]!, data = new Uint8Array(w * h * 4 * px.length)
  px.forEach((p, i) => data.set(p.data, i * w * h * 4))
  const t = new THREE.DataArrayTexture(data, w, h, px.length)
  t.format = THREE.RGBAFormat; t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.generateMipmaps = true; t.anisotropy = 4; t.needsUpdate = true
  return t
}
export async function loadPacked(url: string, srgb: boolean, aniso = 12): Promise<THREE.Texture> {
  const bmp = await createImageBitmap(await (await fetch(url)).blob(), { premultiplyAlpha: 'none', colorSpaceConversion: 'none' })
  const t = new THREE.Texture(bmp as unknown as HTMLImageElement); t.flipY = false; t.premultiplyAlpha = false; t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.minFilter = THREE.LinearMipmapLinearFilter; t.anisotropy = aniso; t.needsUpdate = true
  return t
}
