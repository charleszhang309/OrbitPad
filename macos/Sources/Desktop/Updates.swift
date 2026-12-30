import Foundation

final class GitHubTransport: NSObject, URLSessionTaskDelegate, @unchecked Sendable {
    static let shared = GitHubTransport()
    func urlSession(_ session: URLSession, task: URLSessionTask, willPerformHTTPRedirection response: HTTPURLResponse,
                    newRequest request: URLRequest, completionHandler: @escaping (URLRequest?) -> Void) {
        completionHandler(nil)
    }

    func fetch(_ url:URL, maximum:Int) async throws -> Data {
        guard url.scheme == "https",url.host == "raw.githubusercontent.com" else {throw MacUpdates.invalid}
        let settings=URLSessionConfiguration.ephemeral
        settings.httpCookieStorage=nil
        settings.urlCredentialStorage=nil
        settings.urlCache=nil
        settings.timeoutIntervalForRequest=14
        settings.timeoutIntervalForResource=30
        let session=URLSession(configuration:settings)
        defer {session.invalidateAndCancel()}
        let (stream,response)=try await session.bytes(for:URLRequest(url:url),delegate:self)
        guard let http=response as? HTTPURLResponse,http.statusCode == 200,response.url == url,
              response.expectedContentLength <= maximum else { throw MacUpdates.invalid }
        var data=Data()
        for try await byte in stream {
            guard data.count < maximum else {throw MacUpdates.invalid}
            data.append(byte)
        }
        return data
    }
}

@MainActor
final class UpdateCenter:ObservableObject {
    let current = BuildInfo.current
    @Published var channel:Channel = BuildInfo.current.channel == .stable ? .stable : .preview
    @Published private(set) var checking=false
    @Published private(set) var checked=false
    @Published private(set) var latest:MacRelease?
    @Published private(set) var failure:Problem?

    func check() async {
        guard !checking else {return}
        checking=true; failure=nil; latest=nil; checked=false
        defer {checking=false}
        do {
            let data=try await GitHubTransport.shared.fetch(Project.feed,maximum:262144)
            latest=try MacUpdates.latest(data,chip:current.chip,channel:channel)
            checked=true
        } catch {
            failure=Problem("检查未完成。请检查网络后重试，或查看 Mac 说明。","Couldn’t check for updates. Try again or open the Mac guide.")
        }
    }
}
