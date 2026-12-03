// Print the text Apple's Vision framework reads in each screenshot, so the
// workflow log shows what every screen contains without opening the images.
// Usage: swift ocr.swift a.png b.png ...
import Foundation
import Vision
import AppKit

for path in CommandLine.arguments.dropFirst() {
    guard let image = NSImage(contentsOfFile: path),
          let cg = image.cgImage(forProposedRect: nil, context: nil, hints: nil) else {
        print("\((path as NSString).lastPathComponent) :: (could not read)")
        continue
    }
    let request = VNRecognizeTextRequest()
    request.recognitionLevel = .fast
    try? VNImageRequestHandler(cgImage: cg, options: [:]).perform([request])
    let lines = (request.results ?? []).compactMap { $0.topCandidates(1).first?.string }
    print("\((path as NSString).lastPathComponent) :: " + lines.prefix(18).joined(separator: " | "))
}
