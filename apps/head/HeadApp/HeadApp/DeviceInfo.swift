import Foundation

/// What `hello` says about the phone. Marketing names only: the model identifier is read to pick
/// a name and a default role, and is never sent (protocol invariant 5).
nonisolated enum DeviceInfo {
    /// Hardware identifier such as `iPhone9,1`; in the simulator, the model it imitates.
    static func machineIdentifier() -> String {
        if let simulated = ProcessInfo.processInfo.environment["SIMULATOR_MODEL_IDENTIFIER"] {
            return simulated
        }
        var info = utsname()
        uname(&info)
        return withUnsafeBytes(of: &info.machine) { raw in
            String(decoding: raw.prefix(while: { $0 != 0 }), as: UTF8.self)
        }
    }

    static func marketingName(forIdentifier identifier: String) -> String {
        switch identifier {
        case "iPhone8,1": return "iPhone 6s"
        case "iPhone8,2": return "iPhone 6s Plus"
        case "iPhone9,1", "iPhone9,3": return "iPhone 7"
        case "iPhone9,2", "iPhone9,4": return "iPhone 7 Plus"
        default: return "iPhone"
        }
    }

    static var modelName: String {
        marketingName(forIdentifier: machineIdentifier())
    }

    /// `15.8.8` style, at most 16 characters.
    static var iosVersion: String {
        let v = ProcessInfo.processInfo.operatingSystemVersion
        return "\(v.majorVersion).\(v.minorVersion).\(v.patchVersion)"
    }

    static var appVersion: String {
        Bundle.main.object(forInfoDictionaryKey: "CFBundleShortVersionString") as? String ?? "0"
    }
}
