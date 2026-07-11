#!/usr/bin/env node
/**
 * Generates the PWA manifest PNG icons from scratch (no image/rasterization
 * dependency): a plain Node + zlib PNG encoder drawing the same geometric mark as
 * public/favicon.svg (a circle bisected by a vertical line — a "meridian" line on a
 * globe) onto a solid background. Re-run this after changing the brand colors/mark.
 *
 * Usage: node scripts/generate-pwa-icons.mjs
 */
import { deflateSync } from 'node:zlib'
import { mkdirSync, writeFileSync } from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const __dirname = path.dirname(fileURLToPath(import.meta.url))
const OUT_DIR = path.resolve(__dirname, '../public/icons')

const BG = [11, 13, 18] // #0B0D12
const ACCENT = [45, 212, 191] // #2DD4BF

const CRC_TABLE = (() => {
  const table = new Uint32Array(256)
  for (let n = 0; n < 256; n++) {
    let c = n
    for (let k = 0; k < 8; k++) {
      c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1
    }
    table[n] = c >>> 0
  }
  return table
})()

function crc32(buf) {
  let c = 0xffffffff
  for (let i = 0; i < buf.length; i++) {
    c = CRC_TABLE[(c ^ buf[i]) & 0xff] ^ (c >>> 8)
  }
  return (c ^ 0xffffffff) >>> 0
}

function chunk(type, data) {
  const typeBuf = Buffer.from(type, 'ascii')
  const lenBuf = Buffer.alloc(4)
  lenBuf.writeUInt32BE(data.length, 0)
  const crcBuf = Buffer.alloc(4)
  crcBuf.writeUInt32BE(crc32(Buffer.concat([typeBuf, data])), 0)
  return Buffer.concat([lenBuf, typeBuf, data, crcBuf])
}

function encodePng(width, height, rgba) {
  const signature = Buffer.from([137, 80, 78, 71, 13, 10, 26, 10])

  const ihdrData = Buffer.alloc(13)
  ihdrData.writeUInt32BE(width, 0)
  ihdrData.writeUInt32BE(height, 4)
  ihdrData.writeUInt8(8, 8) // bit depth
  ihdrData.writeUInt8(6, 9) // color type 6 = RGBA
  ihdrData.writeUInt8(0, 10)
  ihdrData.writeUInt8(0, 11)
  ihdrData.writeUInt8(0, 12)
  const ihdr = chunk('IHDR', ihdrData)

  // Each scanline prefixed with filter-type byte 0 (none).
  const raw = Buffer.alloc((width * 4 + 1) * height)
  for (let y = 0; y < height; y++) {
    const rowStart = y * (width * 4 + 1)
    raw[rowStart] = 0
    rgba.copy(raw, rowStart + 1, y * width * 4, (y + 1) * width * 4)
  }
  const idat = chunk('IDAT', deflateSync(raw))
  const iend = chunk('IEND', Buffer.alloc(0))

  return Buffer.concat([signature, ihdr, idat, iend])
}

/** Draws the mark (ring + vertical bar) onto an RGBA buffer of size x size. */
function drawIcon(size, { safeZoneRatio }) {
  const rgba = Buffer.alloc(size * size * 4)
  const cx = size / 2
  const cy = size / 2
  const scale = safeZoneRatio
  const outerR = size * 0.34 * scale
  const ringHalfThickness = (size * 0.07 * scale) / 2
  const lineHalfWidth = (size * 0.07 * scale) / 2
  const lineTop = cy - size * 0.37 * scale
  const lineBottom = cy + size * 0.37 * scale

  for (let y = 0; y < size; y++) {
    for (let x = 0; x < size; x++) {
      const dx = x - cx + 0.5
      const dy = y - cy + 0.5
      const dist = Math.sqrt(dx * dx + dy * dy)
      const onRing = Math.abs(dist - outerR) <= ringHalfThickness
      const onLine = Math.abs(dx) <= lineHalfWidth && y >= lineTop && y <= lineBottom
      const color = onRing || onLine ? ACCENT : BG
      const offset = (y * size + x) * 4
      rgba[offset] = color[0]
      rgba[offset + 1] = color[1]
      rgba[offset + 2] = color[2]
      rgba[offset + 3] = 255
    }
  }
  return rgba
}

mkdirSync(OUT_DIR, { recursive: true })

const targets = [
  { file: 'icon-192.png', size: 192, safeZoneRatio: 1 },
  { file: 'icon-512.png', size: 512, safeZoneRatio: 1 },
  // Maskable icons need content inside a smaller safe zone; OS applies its own crop/mask.
  { file: 'icon-512-maskable.png', size: 512, safeZoneRatio: 0.7 },
  // iOS/iPadOS/macOS Safari "Add to Home Screen/Dock" reads <link rel="apple-touch-icon">,
  // not the manifest, and does not apply its own mask — same full-bleed treatment as icon-192.
  { file: 'apple-touch-icon.png', size: 180, safeZoneRatio: 1 },
]

for (const target of targets) {
  const rgba = drawIcon(target.size, target)
  const png = encodePng(target.size, target.size, rgba)
  writeFileSync(path.join(OUT_DIR, target.file), png)
  console.log(`Wrote ${target.file} (${target.size}x${target.size})`)
}
