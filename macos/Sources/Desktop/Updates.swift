import AppKit
import CoreServices
import CryptoKit

final class GitHubTransport: NSObject, URLSessionTaskDelegate, @unchecked Sendable {
    static let shared = GitHubTransport()
    func urlSession(_ session: URLSession, task: URLSessionTask, willPerformHTTPRedirection response: HTTPURLResponse,
                    newRequest request: URLRequest, completionHandler: @escaping (URLRequest?) -> Void) {
        completionHandler(nil)
    }

    static func templates(_ language:Language) async throws -> [WheelTemplate] {
        try await WheelTemplate.online(language) { file in
            let base = "https://raw.githubusercontent.com/charleszhang309/kine-bridge-plugins/main/"
            guard ["index.json","kine-office.json","kine-adobe.json"].contains(file),
                  let url = URL(string:base+file) else {throw Problem.invalid}
            return try await shared.fetch(url,maximum:150000)
        }
    }

    func fetch(_ url:URL, maximum:Int) async throws -> Data {
        guard !UpdatePolicy.review, url.scheme == "https", url.host == "raw.githubusercontent.com",
              url.port == nil, url.user == nil, url.password == nil else {throw MacUpdates.invalid}
        let settings=URLSessionConfiguration.ephemeral
        settings.httpCookieStorage=nil
        settings.urlCredentialStorage=nil
        settings.urlCache=nil
        settings.timeoutIntervalForRequest=14
        settings.timeoutIntervalForResource=30
        let session=URLSession(configuration:settings)
        defer {session.invalidateAndCancel()}
        let (stream,response)=try await session.bytes(for:URLRequest(url:url),delegate:self)
        guard let http=response as? HTTPURLResponse,response.url == url else {throw MacUpdates.invalid}
        guard http.statusCode == 200 else {throw Problem("GitHub HTTP \(http.statusCode)","GitHub HTTP \(http.statusCode)")}
        guard response.expectedContentLength <= maximum else {throw URLError(.dataLengthExceedsMaximum)}
        var data=Data()
        for try await byte in stream {
            guard data.count < maximum else {throw URLError(.dataLengthExceedsMaximum)}
            data.append(byte)
        }
        return data
    }
}

enum UpdatePolicy {
    static var review: Bool { Bundle.main.bundleIdentifier?.hasSuffix(".Review") == true }
    static let integrity = Problem("安装包来源或完整性验证失败，未安装。请重新下载。",
                                   "Package source or integrity check failed. Nothing was installed. Retry the download.")
    static let backup = Problem("配置备份未完成，原文件已保留。请检查磁盘空间与文件权限后重试。",
                                "Could not back up settings. The original is unchanged. Check available space and permissions.")
    static func due(last: Date?, now: Date) -> Bool {
        guard let last else { return true }
        let elapsed = now.timeIntervalSince(last)
        return elapsed >= 86_400 || elapsed < 0
    }
    static func source(_ item: MacRelease, current: BuildInfo, channel: Channel) throws -> URL {
        guard item.newer(than: current), channel != .development,
              item.arch == .universal || item.arch == current.chip,
              item.channel == .stable || item.channel == channel,
              let url = item.downloadURL else { throw integrity }
        return url
    }
    static func valid(_ response: URLResponse?, url: URL, size: Int) -> Bool {
        guard let http = response as? HTTPURLResponse,
              http.statusCode == 200, http.url?.absoluteString == url.absoluteString,
              http.expectedContentLength == -1 || http.expectedContentLength == Int64(size),
              http.value(forHTTPHeaderField: "Content-Range") == nil else { return false }
        return (http.value(forHTTPHeaderField: "Content-Encoding") ?? "identity").lowercased() == "identity"
    }
    static func hex(_ digest: SHA256.Digest) -> String {
        digest.map { String(format: "%02x", $0) }.joined()
    }
    static func verify(_ file: URL, item: MacRelease) throws {
        let info = try file.resourceValues(forKeys: [.isRegularFileKey, .isSymbolicLinkKey, .fileSizeKey])
        guard info.isRegularFile == true, info.isSymbolicLink != true,
              info.fileSize == item.size else { throw integrity }
        let reader = try FileHandle(forReadingFrom: file)
        defer { try? reader.close() }
        var digest = SHA256(), count = 0
        while let chunk = try reader.read(upToCount: 256 * 1024), !chunk.isEmpty {
            try Task.checkCancellation()
            count += chunk.count
            guard count <= item.size else { throw integrity }
            digest.update(data: chunk)
        }
        guard count == item.size, hex(digest.finalize()) == item.sha256 else { throw integrity }
    }

    static func directory(_ url: URL) throws {
        try FileManager.default.createDirectory(at: url, withIntermediateDirectories: true,
                                                attributes: [.posixPermissions: 0o700])
        let info = try url.resourceValues(forKeys: [.isDirectoryKey, .isSymbolicLinkKey])
        guard info.isDirectory == true, info.isSymbolicLink != true else { throw integrity }
    }

    // Back up exact saved bytes, including unknown fields, without changing the live profile.
    static func preserve(_ store: ProfileStore, build: Int) throws -> Bool {
        let fm = FileManager.default
        do {
            let data: Data
            do { data = try ProfileStore.read(store.location) }
            catch let error as CocoaError where error.code == .fileReadNoSuchFile || error.code == .fileNoSuchFile {
                return false
            }
            try directory(store.backups)
            let tag = hex(SHA256.hash(data: data)).prefix(16)
            let file = store.backups.appendingPathComponent("before-update-\(build)-\(tag).json")
            if !fm.fileExists(atPath:file.path) {
                let temporary = store.backups.appendingPathComponent(UUID().uuidString + ".part")
                defer { try? fm.removeItem(at:temporary) }
                try data.write(to: temporary, options: .withoutOverwriting)
                try fm.setAttributes([.posixPermissions: 0o600], ofItemAtPath: temporary.path)
                try fm.moveItem(at:temporary, to:file)
            }
            guard try ProfileStore.read(file) == data, try ProfileStore.read(store.location) == data
                else { throw backup }
            return true
        } catch { throw backup }
    }
}

// One transfer per click. URLSession owns a temporary file until completion. A malformed
// response or oversized stream cancels the task before it can reach the package cache.
private final class PackageTransfer: NSObject, URLSessionDownloadDelegate, @unchecked Sendable {
    private let url: URL
    private let size: Int
    private let progress: @MainActor @Sendable (Double) -> Void
    // URLSession serializes callbacks on its delegate queue.
    private var percent = -1

    init(url: URL, size: Int, progress: @escaping @MainActor @Sendable (Double) -> Void) {
        self.url = url
        self.size = size
        self.progress = progress
    }
    func urlSession(_ session: URLSession, task: URLSessionTask, willPerformHTTPRedirection response: HTTPURLResponse,
                    newRequest request: URLRequest, completionHandler: @escaping (URLRequest?) -> Void) {
        completionHandler(nil)
    }
    func urlSession(_ session: URLSession, downloadTask: URLSessionDownloadTask, didWriteData bytesWritten: Int64,
                    totalBytesWritten: Int64, totalBytesExpectedToWrite: Int64) {
        guard totalBytesWritten <= Int64(size), UpdatePolicy.valid(downloadTask.response, url: url, size: size)
        else { downloadTask.cancel(); return }
        let value = Int(totalBytesWritten) * 100 / size
        guard value > percent else { return }
        percent = value
        Task { @MainActor [progress] in progress(Double(value) / 100) }
    }
    func urlSession(_ session: URLSession, downloadTask: URLSessionDownloadTask, didFinishDownloadingTo location: URL) {
        // The async download(for:delegate:) completion owns the temporary URL.
    }

    func fetch(into file: URL) async throws {
        let options = URLSessionConfiguration.ephemeral
        options.httpCookieStorage = nil
        options.urlCredentialStorage = nil
        options.urlCache = nil
        options.timeoutIntervalForRequest = 30
        options.timeoutIntervalForResource = 600
        let session = URLSession(configuration: options)
        defer { session.invalidateAndCancel() }
        var request = URLRequest(url:url)
        request.setValue("identity", forHTTPHeaderField: "Accept-Encoding")
        let (temp, response) = try await session.download(for:request, delegate:self)
        defer { try? FileManager.default.removeItem(at:temp) }
        try Task.checkCancellation()
        guard UpdatePolicy.valid(response, url:url, size:size) else { throw UpdatePolicy.integrity }
        try FileManager.default.moveItem(at:temp, to:file)
    }
}

private struct PreparedPackage {
    let file: URL
    let backedUp: Bool

    private static func markDownload(_ file: URL, source: URL) throws {
        var target = file
        var values = try target.resourceValues(forKeys: [.quarantinePropertiesKey])
        if values.quarantineProperties == nil {
            values.quarantineProperties = [
                kLSQuarantineAgentNameKey as String: "OrbitPad",
                kLSQuarantineTypeKey as String: kLSQuarantineTypeWebDownload as String,
                kLSQuarantineTimeStampKey as String: Date(),
                kLSQuarantineDataURLKey as String: source,
                kLSQuarantineOriginURLKey as String: Project.repository
            ]
            try target.setResourceValues(values)
        }
        target.removeAllCachedResourceValues()
        guard try target.resourceValues(forKeys: [.quarantinePropertiesKey]).quarantineProperties != nil
            else { throw UpdatePolicy.integrity }
    }

    // Runs off the main actor. Re-check the cached file and saved profile before every reveal.
    static func prepare(_ item: MacRelease, current: BuildInfo, channel: Channel, localOnly: Bool,
                        progress: @escaping @MainActor @Sendable (Double) -> Void) async throws -> Self {
        guard !UpdatePolicy.review else { throw UpdatePolicy.integrity }
        let source = try UpdatePolicy.source(item, current:current, channel:channel)
        let fm = FileManager.default
        let cache = try fm.url(for:.cachesDirectory, in:.userDomainMask, appropriateFor:nil, create:true)
        let root = cache.appendingPathComponent("io.github.charleszhang309.OrbitPad.Updates", isDirectory:true)
        let directory = root.appendingPathComponent(item.sha256, isDirectory:true)
        try UpdatePolicy.directory(root)
        try UpdatePolicy.directory(directory)
        let file = directory.appendingPathComponent(item.filename)
        try Task.checkCancellation()
        var cached = fm.fileExists(atPath:file.path)
        if cached {
            do { try UpdatePolicy.verify(file, item:item) }
            catch let error as Problem where error == UpdatePolicy.integrity {
                let info = try file.resourceValues(forKeys:[.isRegularFileKey, .isSymbolicLinkKey])
                guard !localOnly, info.isRegularFile == true, info.isSymbolicLink != true else { throw error }
                // Only remove a damaged regular file in this digest's private cache directory.
                try fm.removeItem(at:file)
                cached = false
            }
        }
        if !cached {
            guard !localOnly else { throw UpdatePolicy.integrity }
            let partial = directory.appendingPathComponent(UUID().uuidString+".part")
            defer { try? fm.removeItem(at:partial) }
            let transfer = PackageTransfer(url:source, size:item.size, progress:progress)
            try await transfer.fetch(into:partial)
            await progress(1)
            try UpdatePolicy.verify(partial, item:item)
            try markDownload(partial, source:source)
            try Task.checkCancellation()
            try fm.moveItem(at:partial, to:file)
        } else {
            await progress(1)
            try markDownload(file, source:source)
        }
        try Task.checkCancellation()
        return Self(file:file, backedUp:try UpdatePolicy.preserve(.local, build:item.build))
    }
}

@MainActor
final class UpdateCenter: ObservableObject {
    private enum Keys {
        static let channel = "macUpdates.channel"
        static let automatic = "macUpdates.checkAtLaunch"
        static func last(_ channel: Channel) -> String { "macUpdates.lastAttempt." + channel.rawValue }
    }
    let current = BuildInfo.current
    let offline = UpdatePolicy.review
    private let defaults = UserDefaults.standard
    @Published var channel: Channel {
        didSet {
            guard channel != oldValue else { return }
            cancel()
            latest = nil
            checked = false
            package = nil
            failure = nil
            if !offline { defaults.set(channel.rawValue, forKey:Keys.channel) }
        }
    }
    @Published var automatic: Bool {
        didSet {
            if !offline { defaults.set(automatic, forKey:Keys.automatic) }
            if !automatic && automaticCheck { cancel() }
        }
    }
    @Published private(set) var checking = false
    @Published private(set) var checked = false
    @Published private(set) var latest: MacRelease?
    @Published private(set) var failure: Problem?
    @Published private(set) var progress: Double?
    @Published private var package: PreparedPackage?
    private var task: Task<Void,Never>?
    private var ticket = UUID()
    private var started = false
    private var automaticCheck = false
    var working: Bool { checking || progress != nil }
    var ready: Bool { package != nil }
    var backedUp: Bool { package?.backedUp == true }

    init() {
        let fallback: Channel = BuildInfo.current.channel == .stable ? .stable : .preview
        let saved = UserDefaults.standard.string(forKey:Keys.channel).flatMap(Channel.init(rawValue:)) ?? fallback
        channel = saved == .development ? fallback : saved
        automatic = !UpdatePolicy.review && (UserDefaults.standard.object(forKey:Keys.automatic) as? Bool ?? true)
    }

    func startIfNeeded() {
        guard !started else { return }
        started = true
        guard !offline, automatic, current.channel != .development,
              UpdatePolicy.due(last:defaults.object(forKey:Keys.last(channel)) as? Date, now:Date()) else { return }
        check(atLaunch:true)
    }

    func cancel() {
        ticket = UUID()
        task?.cancel()
        task = nil
        automaticCheck = false
        checking = false
        progress = nil
    }

    func check(atLaunch: Bool = false) {
        guard !offline, !working else { return }
        let id = UUID()
        ticket = id
        automaticCheck = atLaunch
        checking = true
        checked = false
        latest = nil
        failure = nil
        package = nil
        defaults.set(Date(), forKey:Keys.last(channel))
        task = Task { [weak self] in
            do {
                let data = try await GitHubTransport.shared.fetch(Project.feed, maximum:262_144)
                guard let self, self.ticket == id else { return }
                self.latest = try MacUpdates.latest(data, chip:self.current.chip, channel:self.channel)
                self.checked = true
            } catch {
                guard let self, self.ticket == id else { return }
                self.failure = (error as? Problem) ?? Problem(
                    "检查未完成。请检查网络后重试，或查看 Mac 说明。",
                    "Couldn’t check for updates. Try again or open the Mac guide.")
            }
            guard let self, self.ticket == id else { return }
            self.checking = false
            self.automaticCheck = false
            self.task = nil
        }
    }

    func download() {
        guard !offline, !working, checked, let item = latest, item.newer(than:current) else { return }
        let id = UUID(), reveal = ready, selected = channel, info = current
        ticket = id
        progress = reveal ? 1 : 0
        failure = nil
        let report: @MainActor @Sendable (Double) -> Void = { [weak self] value in
            guard let self, self.ticket == id, let previous = self.progress else { return }
            self.progress = max(previous, value)
        }
        task = Task { [weak self] in
            do {
                let result = try await PreparedPackage.prepare(item, current:info, channel:selected,
                                                                localOnly:reveal, progress:report)
                guard let self, self.ticket == id else { return }
                self.package = result
                if reveal { NSWorkspace.shared.activateFileViewerSelecting([result.file]) }
            } catch {
                guard let self, self.ticket == id else { return }
                self.package = nil
                self.failure = (error as? Problem) ?? Problem(
                    "下载或文件校验未完成。请检查网络和可用空间后重试。当前应用和配置未改变。",
                    "Download or verification failed. Check your connection and free space, then retry. Your app and settings are unchanged.")
            }
            guard let self, self.ticket == id else { return }
            self.progress = nil
            self.task = nil
        }
    }
}
