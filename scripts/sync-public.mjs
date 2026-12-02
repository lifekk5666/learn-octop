// 把站点需要的少量静态资产同步到 public/（VitePress 的静态根）。
// 章节正文里的图片走 markdown 相对引用，由 VitePress 自行处理，无需拷贝。
import fs from 'node:fs'
import path from 'node:path'

const root = path.resolve(import.meta.dirname, '..')
const dest = path.join(root, 'public', 'assets')

const files = [
  'ch02-agent-loop-v2.svg',
  'brand/avatar.svg',
  'brand/social-preview.png'
]

fs.mkdirSync(path.join(dest, 'brand'), { recursive: true })
for (const rel of files) {
  const src = path.join(root, 'assets', rel)
  const out = path.join(dest, rel)
  fs.copyFileSync(src, out)
  console.log(`synced assets/${rel}`)
}
