import Foundation

// Internal helpers that mirror the constraints of `head-protocol.schema.json`.
// Every failure is reported as error 1004 (field missing, wrong type or out of range).

func fieldError(_ message: String) -> ProtocolError {
    ProtocolError(code: ErrorCode.invalidField, message: message)
}

func require(_ condition: Bool, _ message: @autoclosure () -> String) throws {
    if !condition {
        throw fieldError(message())
    }
}

func requireRange<T: Comparable>(_ value: T, _ lower: T, _ upper: T, _ name: String) throws {
    if value < lower || value > upper {
        throw fieldError("\(name) out of range")
    }
}

func requireRange<T: Comparable>(_ value: T?, _ lower: T, _ upper: T, _ name: String) throws {
    if let value {
        try requireRange(value, lower, upper, name)
    }
}

func requireAtLeast<T: Comparable>(_ value: T, _ lower: T, _ name: String) throws {
    if value < lower {
        throw fieldError("\(name) must be at least \(lower)")
    }
}

func requireAtLeast<T: Comparable>(_ value: T?, _ lower: T, _ name: String) throws {
    if let value {
        try requireAtLeast(value, lower, name)
    }
}

/// JSON Schema `maxLength` counts Unicode code points, not grapheme clusters.
func requireMaxLength(_ value: String, _ maximum: Int, _ name: String) throws {
    if value.unicodeScalars.count > maximum {
        throw fieldError("\(name) longer than \(maximum) characters")
    }
}

/// Strict `YYYY-MM-DD` check (RFC 3339 `full-date`), including month lengths and leap years.
func isValidISODate(_ text: String) -> Bool {
    let scalars = Array(text.unicodeScalars)
    guard scalars.count == 10, scalars[4] == "-", scalars[7] == "-" else { return false }

    func digits(_ range: Range<Int>) -> Int? {
        var value = 0
        for index in range {
            let scalar = scalars[index]
            guard scalar.value >= 0x30 && scalar.value <= 0x39 else { return nil }
            value = value * 10 + Int(scalar.value - 0x30)
        }
        return value
    }

    guard let year = digits(0..<4), let month = digits(5..<7), let day = digits(8..<10) else {
        return false
    }
    guard month >= 1 && month <= 12 else { return false }

    let isLeap = (year % 4 == 0 && year % 100 != 0) || year % 400 == 0
    let monthLengths = [31, isLeap ? 29 : 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
    return day >= 1 && day <= monthLengths[month - 1]
}

/// A coding key that accepts any string. Used to check that a JSON value is an object.
struct AnyCodingKey: CodingKey {
    var stringValue: String
    var intValue: Int? { nil }

    init?(stringValue: String) {
        self.stringValue = stringValue
    }

    init?(intValue: Int) {
        return nil
    }
}

extension KeyedDecodingContainer {
    /// A field that must be present but may be `null`. The schema marks these as required
    /// with `anyOf` integer or null (for example `battery_level` in `heartbeat`).
    func decodeNullableField<T: Decodable>(_ type: T.Type, forKey key: Key) throws -> T? {
        guard contains(key) else {
            throw DecodingError.keyNotFound(
                key,
                DecodingError.Context(
                    codingPath: codingPath,
                    debugDescription: "required field \(key.stringValue) is missing"
                )
            )
        }
        if try decodeNil(forKey: key) {
            return nil
        }
        return try decode(type, forKey: key)
    }
}

extension KeyedEncodingContainer {
    /// Encodes an explicit `null` when the value is nil, as the schema requires for
    /// required-but-nullable fields.
    mutating func encodeNullable<T: Encodable>(_ value: T?, forKey key: Key) throws {
        if let value {
            try encode(value, forKey: key)
        } else {
            try encodeNil(forKey: key)
        }
    }
}
