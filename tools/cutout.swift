// Cut people out of a painting, free, with Apple Vision.
//   ./cutout <in.png> <x> <y> <w> <h> <out prefix>    (crop box in pixels, from the top left)
// Writes <prefix>-N.png, one per person found in the crop, and <prefix>-fgN.png, one per foreground object.
import Foundation; import Vision; import CoreImage; import AppKit
let a = CommandLine.arguments
let src = CIImage(contentsOf: URL(fileURLWithPath: a[1]))!
let x = Double(a[2])!, y = Double(a[3])!, w = Double(a[4])!, h = Double(a[5])!
let ctx = CIContext()
let crop = ctx.createCGImage(src, from: CGRect(x: x, y: src.extent.height - y - h, width: w, height: h))!
let handler = VNImageRequestHandler(cgImage: crop)
func save(_ b: CVPixelBuffer, _ p: String) { let i = CIImage(cvPixelBuffer: b)
  try! ctx.writePNGRepresentation(of: i, to: URL(fileURLWithPath: p), format: .RGBA8, colorSpace: CGColorSpace(name: CGColorSpace.sRGB)!) }
let people = VNGeneratePersonInstanceMaskRequest(), fg = VNGenerateForegroundInstanceMaskRequest()
try handler.perform([people, fg])
if let r = people.results?.first { for i in r.allInstances { save(try r.generateMaskedImage(ofInstances: [i], from: handler, croppedToInstancesExtent: false), "\(a[6])-\(i).png") }; print("people", r.allInstances.count) }
if let r = fg.results?.first { for i in r.allInstances { save(try r.generateMaskedImage(ofInstances: [i], from: handler, croppedToInstancesExtent: false), "\(a[6])-fg\(i).png") }; print("foreground", r.allInstances.count) }
