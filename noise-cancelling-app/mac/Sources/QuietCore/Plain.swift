// A history entry as JSON can hold it: a complex number is `[re, im]`.
import Foundation

public func plain(_ value: Any) -> Any {
    switch value {
    case let z as Cx: return [plain(z.re), plain(z.im)]
    case let list as [Any]: return list.map(plain)
    case let map as [String: Any]: return map.mapValues(plain)
    case let number as Double: return number.isFinite ? number : NSNull() as Any
    default: return value
    }
}
