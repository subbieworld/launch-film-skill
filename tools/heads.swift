// Find everyone's head in every frame of a clip, free, with Apple Vision (whole frame plus zoomed tiles for small people).
//   ./heads <frames dir> <out.json>    -> {"0001.jpg": [[x, y of the top of the head, body width, confidence, is cream jacket], ...]}
import Foundation; import Vision; import CoreImage
let a = CommandLine.arguments, ctx = CIContext(); var out: [String: [[Double]]] = [:]
for f in try FileManager.default.contentsOfDirectory(atPath: a[1]).filter({ $0.hasSuffix(".jpg") && !$0.hasPrefix(".") }).sorted() { try autoreleasepool {
  let img = CIImage(contentsOf: URL(fileURLWithPath: a[1] + "/" + f))!, W = img.extent.width, H = img.extent.height
  var px = [UInt8](repeating: 0, count: Int(W * H) * 4); ctx.render(img, toBitmap: &px, rowBytes: Int(W) * 4, bounds: img.extent, format: .RGBA8, colorSpace: CGColorSpace(name: CGColorSpace.sRGB)!)
  var tiles = [CGRect(x: 0, y: 0, width: W, height: H)]
  for (n, m) in [(3, 2), (5, 4)] { let w = W / CGFloat(n) * 1.4, h = H / CGFloat(m) * 1.4; for i in 0..<n { for j in 0..<m { tiles.append(CGRect(x: (W - w) * CGFloat(i) / CGFloat(n - 1), y: (H - h) * CGFloat(j) / CGFloat(m - 1), width: w, height: h)) } } }
  var b: [(CGRect, Double)] = []
  for t in tiles { let k = max(1, 1400 / t.width), c = img.cropped(to: t).transformed(by: CGAffineTransform(translationX: -t.minX, y: -t.minY)).transformed(by: CGAffineTransform(scaleX: k, y: k))
    guard let g = ctx.createCGImage(c, from: c.extent) else { continue }
    let r = VNDetectHumanRectanglesRequest(); r.upperBodyOnly = true; try VNImageRequestHandler(cgImage: g).perform([r])
    for o in r.results ?? [] where o.confidence > 0.35 { let q = o.boundingBox; let R = CGRect(x: t.minX + q.minX * t.width, y: t.minY + q.minY * t.height, width: q.width * t.width, height: q.height * t.height)
      // Boxes cut by a tile's edge are half people: skip them unless it's the picture's own edge.
      if (q.maxY > 0.995 && t.maxY < H - 1) || (q.minX < 0.005 && t.minX > 1) || (q.maxX > 0.995 && t.maxX < W - 1) { continue }
      b.append((R, Double(o.confidence))) } }
  b.sort { $0.1 > $1.1 }; var keep: [(CGRect, Double)] = []
  for x in b { if keep.contains(where: { let i = $0.0.intersection(x.0); let s = i.isNull ? 0 : i.width * i.height; return s / min($0.0.width * $0.0.height, x.0.width * x.0.height) > 0.55 }) { continue }; keep.append(x) }
  out[f] = keep.map { (r, c) in var cream = 0, n = 0, purple = 0
    for i in 0..<12 { for j in 0..<12 { let x = Int(r.minX + r.width * (0.25 + 0.5 * Double(i) / 11)), y = Int(H - (r.minY + r.height * (0.05 + 0.4 * Double(j) / 11))); if x < 0 || y < 0 || x >= Int(W) || y >= Int(H) { continue }
      let p = (y * Int(W) + x) * 4, R = Int(px[p]), G = Int(px[p+1]), B = Int(px[p+2]); n += 1; if R > 130 && G > 110 && R > B + 15 { cream += 1 }; if B > G + 14 && R > G + 2 { purple += 1 } } }
    return [r.midX, H - r.maxY, r.width, c, n > 0 ? Double(cream) / Double(n) : 0, n > 0 ? Double(purple) / Double(n) : 0] }
} }
try JSONSerialization.data(withJSONObject: out).write(to: URL(fileURLWithPath: a[2])); print(out.count, "frames")
