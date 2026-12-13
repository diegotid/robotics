import Foundation

/// Reads the expiry date of the provisioning profile embedded in the app, for `hello`'s
/// `profile_expires`. A development or Ad Hoc build carries `embedded.mobileprovision`; the
/// simulator and App Store builds do not, and then the answer is nil.
nonisolated enum ProvisioningProfile {
    /// `YYYY-MM-DD` (UTC) of the profile, or nil if the app has none or it cannot be read.
    static let embeddedExpiry: String? = {
        guard
            let url = Bundle.main.url(forResource: "embedded", withExtension: "mobileprovision"),
            let data = try? Data(contentsOf: url)
        else { return nil }
        return expiryDate(inProfile: data)
    }()

    /// The profile file is a signed CMS envelope with a plain XML property list inside. Cut the
    /// list out by its markers instead of verifying the signature: this is information for the
    /// bridge, not a security check.
    static func expiryDate(inProfile data: Data) -> String? {
        guard
            let start = data.range(of: Data("<?xml".utf8)),
            let end = data.range(of: Data("</plist>".utf8), options: .backwards),
            start.lowerBound < end.upperBound,
            let object = try? PropertyListSerialization.propertyList(
                from: Data(data[start.lowerBound..<end.upperBound]), options: [], format: nil),
            let dictionary = object as? [String: Any],
            let date = dictionary["ExpirationDate"] as? Date
        else { return nil }
        return utcDay(date)
    }

    static func utcDay(_ date: Date) -> String {
        var calendar = Calendar(identifier: .gregorian)
        calendar.timeZone = TimeZone(secondsFromGMT: 0) ?? .current
        let parts = calendar.dateComponents([.year, .month, .day], from: date)
        return String(format: "%04d-%02d-%02d", parts.year ?? 0, parts.month ?? 0, parts.day ?? 0)
    }
}
