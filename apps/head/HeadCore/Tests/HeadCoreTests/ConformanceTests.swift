import Foundation
import XCTest

@testable import HeadCore

/// Runs the shared corpus in `apps/head/conformance`. The Python bridge runs the same files.
final class ConformanceTests: XCTestCase {
    /// `.../apps/head/HeadCore/Tests/HeadCoreTests/ConformanceTests.swift` -> `.../apps/head/conformance`
    private static var corpusURL: URL {
        URL(fileURLWithPath: #filePath)
            .deletingLastPathComponent()  // HeadCoreTests
            .deletingLastPathComponent()  // Tests
            .deletingLastPathComponent()  // HeadCore
            .deletingLastPathComponent()  // head
            .appendingPathComponent("conformance", isDirectory: true)
    }

    private func files(in subdirectory: String) throws -> [URL] {
        let directory = Self.corpusURL.appendingPathComponent(subdirectory, isDirectory: true)
        let urls = try FileManager.default.contentsOfDirectory(at: directory, includingPropertiesForKeys: nil)
        return urls
            .filter { $0.pathExtension == "json" }
            .sorted { $0.lastPathComponent < $1.lastPathComponent }
    }

    func testEveryValidMessageDecodesAndRoundTrips() throws {
        let urls = try files(in: "valid")
        XCTAssertFalse(urls.isEmpty, "the valid corpus is empty or was not found")
        for url in urls {
            let name = url.lastPathComponent
            let data = try Data(contentsOf: url)
            let envelope: Envelope
            do {
                envelope = try HeadCodec.decode(data)
            } catch {
                XCTFail("\(name) was rejected: \(error)")
                continue
            }
            let encoded = try HeadCodec.encode(envelope)
            let again = try HeadCodec.decode(encoded)
            XCTAssertEqual(envelope, again, "\(name) does not survive a round trip")
        }
    }

    func testValidCorpusCoversEveryMessageType() throws {
        var seen = Set<MessageType>()
        for url in try files(in: "valid") {
            let envelope = try HeadCodec.decode(try Data(contentsOf: url))
            seen.insert(envelope.message.type)
        }
        XCTAssertEqual(seen, Set(MessageType.allCases))
    }

    func testEveryInvalidMessageIsRejectedWithTheExpectedCode() throws {
        let urls = try files(in: "invalid")
        XCTAssertFalse(urls.isEmpty, "the invalid corpus is empty or was not found")
        for url in urls {
            let name = url.lastPathComponent
            guard let expected = Int(name.prefix(4)) else {
                XCTFail("\(name) does not start with a four-digit error code")
                continue
            }
            let data = try Data(contentsOf: url)
            do {
                _ = try HeadCodec.decode(data)
                XCTFail("\(name) was accepted")
            } catch let error as ProtocolError {
                XCTAssertEqual(error.code, expected, "\(name): \(error.message)")
            } catch {
                XCTFail("\(name): unexpected error \(error)")
            }
        }
    }

    func testDirectionSetsPartitionTheMessageTypes() {
        let union = MessageType.bridgeToApp.union(MessageType.appToBridge)
        XCTAssertEqual(union, Set(MessageType.allCases))
        XCTAssertEqual(
            MessageType.bridgeToApp.intersection(MessageType.appToBridge),
            [.error]
        )
    }
}
