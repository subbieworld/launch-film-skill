// People in front of the type: cuts the people out of every frame of a clip, free, with Apple Vision.
//   ./matte <frames dir> <out dir> [purple]     frames are NNNN.jpg; out gets NNNN.png (people only, the rest clear)
// "purple" also keeps violet suits, for far-away people too small for Vision.
import Foundation; import Vision; import CoreImage; import CoreGraphics; import ImageIO; import UniformTypeIdentifiers
let a = CommandLine.arguments, key = a.count > 3 && a[3] == "purple"
let ctx = CIContext(), space = CGColorSpace(name: CGColorSpace.sRGB)!
for f in try FileManager.default.contentsOfDirectory(atPath: a[1]).filter({ $0.hasSuffix(".jpg") && !$0.hasPrefix(".") }).sorted() {
  try autoreleasepool {
    let img = CIImage(contentsOf: URL(fileURLWithPath: a[1] + "/" + f))!, W = Int(img.extent.width), H = Int(img.extent.height)
    let req = VNGeneratePersonSegmentationRequest(); req.qualityLevel = .accurate; req.outputPixelFormat = kCVPixelFormatType_OneComponent8
    try VNImageRequestHandler(ciImage: img).perform([req])
    var m = CIImage(cvPixelBuffer: req.results!.first!.pixelBuffer)
    m = m.transformed(by: CGAffineTransform(scaleX: CGFloat(W) / m.extent.width, y: CGFloat(H) / m.extent.height))
    var px = [UInt8](repeating: 0, count: W * H * 4), mk = [UInt8](repeating: 0, count: W * H)
    ctx.render(img, toBitmap: &px, rowBytes: W * 4, bounds: img.extent, format: .RGBA8, colorSpace: space)
    ctx.render(m, toBitmap: &mk, rowBytes: W, bounds: img.extent, format: .R8, colorSpace: nil)
    for i in 0..<(W * H) {
      var al = Float(mk[i]) / 255
      if key { let r = Float(px[i*4]), g = Float(px[i*4+1]), b = Float(px[i*4+2]); al = max(al, min(1, max(0, (b - g - 10) / 16)) * min(1, max(0, (r - g - 3) / 8))) }
      for c in 0..<3 { px[i*4+c] = UInt8(Float(px[i*4+c]) * al) }; px[i*4+3] = UInt8(al * 255)
    }
    let g = CGContext(data: &px, width: W, height: H, bitsPerComponent: 8, bytesPerRow: W * 4, space: space, bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
    let d = CGImageDestinationCreateWithURL(URL(fileURLWithPath: a[2] + "/" + f.replacingOccurrences(of: ".jpg", with: ".png")) as CFURL, UTType.png.identifier as CFString, 1, nil)!
    CGImageDestinationAddImage(d, g.makeImage()!, nil); CGImageDestinationFinalize(d)
  }
}
