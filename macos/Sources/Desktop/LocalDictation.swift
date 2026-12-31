import AppKit
import AVFoundation
import Speech

/// One capture session per physical press. Only its serial queue touches AVFoundation or
/// appends to the request. Release closes the gate synchronously, even during device startup.
private final class LocalMicrophone: NSObject, AVCaptureAudioDataOutputSampleBufferDelegate, @unchecked Sendable {
    private let queue = DispatchQueue(label: "OrbitPad.speech.capture", qos: .userInitiated)
    private let lock = NSLock()
    private var stopped = false
    private var interrupted = false
    private var lastBuffer = 0.0
    private var running: AVCaptureSession?
    private var output: AVCaptureAudioDataOutput?
    private var observers: [NSObjectProtocol] = []
    private let request: SFSpeechAudioBufferRecognitionRequest
    private let report: @MainActor @Sendable (Bool) -> Void

    init(_ request: SFSpeechAudioBufferRecognitionRequest,
         report: @escaping @MainActor @Sendable (Bool) -> Void) {
        self.request = request
        self.report = report
    }

    var failed: Bool { lock.withLock { interrupted } }
    var stalled: Bool {
        lock.withLock { !stopped && lastBuffer != 0 && ProcessInfo.processInfo.systemUptime - lastBuffer > 3 }
    }
    private var closed: Bool { lock.withLock { stopped } }

    func start() {
        queue.async { [self] in
            guard !closed else { return }
            guard AVCaptureDevice.authorizationStatus(for: .audio) == .authorized,
                  SFSpeechRecognizer.authorizationStatus() == .authorized,
                  request.requiresOnDeviceRecognition,
                  let device = AVCaptureDevice.default(for: .audio), device.isConnected,
                  let input = try? AVCaptureDeviceInput(device: device) else { interrupt(); return }
            let session = AVCaptureSession()
            let sink = AVCaptureAudioDataOutput()
            guard session.canAddInput(input), !closed else { interrupt(); return }
            session.addInput(input)
            guard session.canAddOutput(sink), !closed else { interrupt(); return }
            session.addOutput(sink)
            sink.setSampleBufferDelegate(self, queue: queue)
            output = sink
            running = session
            func observe(_ name: Notification.Name, _ object: AnyObject) {
                observers.append(NotificationCenter.default.addObserver(forName: name, object: object,
                    queue: nil) { [weak self] _ in self?.interrupt() })
            }
            observe(AVCaptureSession.runtimeErrorNotification, session)
            observe(AVCaptureSession.wasInterruptedNotification, session)
            observe(AVCaptureSession.didStopRunningNotification, session)
            observe(AVCaptureDevice.wasDisconnectedNotification, device)
            guard !closed else { return }
            session.startRunning()
            if !session.isRunning || !device.isConnected { interrupt() }
        }
    }

    func captureOutput(_ output: AVCaptureOutput, didOutput sampleBuffer: CMSampleBuffer,
                       from connection: AVCaptureConnection) {
        guard sampleBuffer.isValid, sampleBuffer.dataReadiness == .ready,
              sampleBuffer.numSamples > 0 else { interrupt(); return }
        var first = false
        lock.withLock {
            guard !stopped else { return }
            first = lastBuffer == 0
            lastBuffer = ProcessInfo.processInfo.systemUptime
        }
        guard !closed else { return }
        request.appendAudioSampleBuffer(sampleBuffer)
        if first { Task { @MainActor [report] in report(true) } }
    }

    private func interrupt() {
        let notify = lock.withLock {
            guard !stopped, !interrupted else { return false }
            interrupted = true
            return true
        }
        if notify {
            stop()
            Task { @MainActor [report] in report(false) }
        }
    }

    func stop() {
        let close = lock.withLock {
            guard !stopped else { return false }
            stopped = true
            return true
        }
        guard close else { return }
        queue.async { [self] in
            for token in observers { NotificationCenter.default.removeObserver(token) }
            observers.removeAll()
            output?.setSampleBufferDelegate(nil, queue: nil)
            running?.stopRunning()
            output = nil
            running = nil
            request.endAudio()
        }
    }
}

@MainActor
final class LocalDictation: ObservableObject {
    enum State: Equatable { case idle, requesting, waitingForHold, listening, transcribing }
    @Published private(set) var state = State.idle
    @Published private(set) var isReady = false
    @Published private var availability = ""
    @Published private var inputStarted = false
    @Published var language = Language.system {
        didSet {
            if language != oldValue {
                if isActive { cancel() }
                refreshPermissions()
            }
        }
    }
    var feedback: ((String) -> Void)?
    var onEnd: (() -> Void)?
    var isActive: Bool { state == .waitingForHold || state == .listening || state == .transcribing }
    var status: String {
        switch state {
        case .idle, .waitingForHold: return availability
        case .requesting: return language("等待系统授权…", "Awaiting permission…")
        case .listening:
            return inputStarted
                ? language("正在本机听写，松开转写，Esc 取消", "Listening on device. Release to transcribe. Esc cancels.")
                : language("正在准备麦克风…", "Preparing microphone…")
        case .transcribing: return language("正在本机转写，Esc 取消", "Transcribing on device. Esc cancels.")
        }
    }

    private var session = VoiceSession()
    private var pinned: ProtectedComposer?
    private var microphone: LocalMicrophone?
    private var recognizer: SFSpeechRecognizer?
    private var job: SFSpeechRecognitionTask?
    private var watchdog: Task<Void, Never>?
    private var deadline = 0.0
    private var review: Bool { Bundle.main.bundleIdentifier?.hasSuffix(".Review") == true }
    private var permissions: Bool {
        !review && AVCaptureDevice.authorizationStatus(for: .audio) == .authorized &&
            SFSpeechRecognizer.authorizationStatus() == .authorized
    }
    private var noSpeech: String { language("本机听写不可用，已停止。", "On-device dictation unavailable. Stopped.") }
    private var noMicrophone: String { language("麦克风不可用或已断开。", "Microphone unavailable or disconnected.") }
    private var now: Double { ProcessInfo.processInfo.systemUptime }

    init() {
        availability = language("使用前请检查听写权限。", "Check permissions before dictating.")
    }

    private func supportedRecognizer() -> SFSpeechRecognizer? {
        guard permissions else { return nil }
        let locale = Locale(identifier: language == .zh ? "zh-CN" : "en-US")
        guard let engine = SFSpeechRecognizer(locale: locale),
              engine.supportsOnDeviceRecognition, engine.isAvailable else { return nil }
        return engine
    }

    /// This only checks status. Access is never requested on launch or on a gesture.
    func refreshPermissions() {
        if isActive && !permissions { cancel() }
        guard state == .idle else { return }
        isReady = false
        if review {
            availability = language("预览副本已停用录音。", "Capture is disabled in the review copy.")
        } else if !permissions {
            availability = language("需要在系统中允许麦克风和语音识别。", "Allow Microphone and Speech Recognition in macOS.")
        } else if AVCaptureDevice.default(for: .audio)?.isConnected != true {
            availability = noMicrophone
        } else if supportedRecognizer() == nil {
            availability = language("当前语言的本机听写不可用，不会切换到云端。", "On-device recognition unavailable for this language. No cloud fallback.")
        } else {
            isReady = true
            availability = language("本机听写可用 · 简体中文", "On-device recognition ready · English (US)")
        }
    }

    /// Only a deliberate click in Settings can call this method. No recording follows a grant.
    func requestPermissions() {
        guard state == .idle, !review else { refreshPermissions(); return }
        state = .requesting
        Task { [weak self] in
            if AVCaptureDevice.authorizationStatus(for: .audio) == .notDetermined {
                _ = await AVCaptureDevice.requestAccess(for: .audio)
            }
            if AVCaptureDevice.authorizationStatus(for: .audio) == .authorized,
               SFSpeechRecognizer.authorizationStatus() == .notDetermined {
                await withCheckedContinuation { (continuation: CheckedContinuation<Void, Never>) in
                    SFSpeechRecognizer.requestAuthorization { _ in continuation.resume() }
                }
            }
            guard let self, self.state == .requesting else { return }
            self.state = .idle
            self.refreshPermissions()
            self.feedback?(self.status)
        }
    }

    func start(target: Target, mouseButton: Int? = nil, holdMS: Int = 0) {
        guard state == .idle, let id = session.start() else { return }
        state = mouseButton == nil ? .listening : .waitingForHold
        inputStarted = false
        let threshold = now + Double(holdMS) / 1000
        Task { [weak self] in
            guard let self, self.session.id == id else { return }
            // Pin the original editor outside the event tap. A short click
            // never creates a recognition request or opens an audio device.
            let editor = Result { try ProtectedComposer(target: target) }
            if let number = mouseButton {
                let delay = max(0, threshold - self.now)
                try? await Task.sleep(nanoseconds: UInt64(delay * 1_000_000_000))
                guard self.session.id == id, self.state == .waitingForHold else { return }
                guard let button = CGMouseButton(rawValue: UInt32(number)),
                      CGEventSource.buttonState(.hidSystemState, button: button) else {
                    self.end(nil)
                    return
                }
                self.state = .listening
            }
            self.begin(editor, id: id)
        }
    }

    private func begin(_ editor: Result<ProtectedComposer, Error>, id: UUID) {
        guard id == session.id, state == .listening else { return }
        deadline = now + 5
        guard permissions else {
            end(language("请先在设置中授权麦克风和语音识别。", "Allow microphone and speech recognition in Settings first."))
            return
        }
        do {
            let original = try editor.get()
            try original.check()
            pinned = original
        } catch { end((error as? Problem)?.message(language) ?? Problem.target.message(language)); return }
        guard let engine = supportedRecognizer() else { end(noSpeech, unavailable: true); return }
        let request = SFSpeechAudioBufferRecognitionRequest()
        request.shouldReportPartialResults = false
        request.requiresOnDeviceRecognition = true
        request.taskHint = .dictation
        guard engine.supportsOnDeviceRecognition, request.requiresOnDeviceRecognition else {
            end(noSpeech, unavailable: true); return
        }
        recognizer = engine
        job = engine.recognitionTask(with: request) { [weak self] result, error in
            guard error != nil || result?.isFinal == true else { return }
            let text = error == nil ? result?.bestTranscription.formattedString : nil
            Task { @MainActor [weak self] in await self?.result(text, id: id) }
        }
        let source = LocalMicrophone(request) { [weak self] started in
            guard let self, self.session.id == id else { return }
            guard started else { self.end(self.noMicrophone, unavailable: true); return }
            guard self.session.acknowledgeAudio(id) else { return }
            self.inputStarted = true
            self.deadline = self.now + 45
            self.feedback?(self.status)
        }
        microphone = source
        feedback?(status)
        source.start()
        watchdog = Task { [weak self] in
            while !Task.isCancelled {
                do { try await Task.sleep(nanoseconds: 320_000_000) } catch { return }
                guard let self, self.session.id == id else { return }
                if self.now > self.deadline {
                    self.end(self.language("听写超时，已取消。", "Dictation timed out and was cancelled.")); return
                }
                if self.microphone?.stalled == true || self.microphone?.failed == true {
                    self.end(self.noMicrophone, unavailable: true); return
                }
                guard self.permissions, self.recognizer?.supportsOnDeviceRecognition == true else {
                    self.end(self.noSpeech, unavailable: true); return
                }
                do { try self.pinned?.check() }
                catch { self.end((error as? Problem)?.message(self.language) ?? self.noSpeech); return }
            }
        }
    }

    func finish() {
        if state == .waitingForHold { end(nil); return }
        guard state == .listening else { return }
        guard session.release() else {
            end(language("未采集到语音，已取消。", "No speech captured. Cancelled.")); return
        }
        state = .transcribing
        deadline = now + 15
        microphone?.stop()
        feedback?(status)
    }

    private func result(_ text: String?, id: UUID) async {
        guard id == session.id else { return }
        guard session.acceptsFinal(id), let text, !text.isEmpty, let pinned, microphone?.failed == false,
              permissions, now <= deadline, recognizer?.supportsOnDeviceRecognition == true else {
            end(noSpeech); return
        }
        guard watchdog != nil else {return}
        watchdog?.cancel()
        watchdog=nil
        do {
            try await pinned.insert(text)
            guard session.id==id else{return}
            end(language("转写已填入，请核对后手动发送。", "Transcript inserted. Review and send manually."))
        } catch {
            guard session.id==id else{return}
            end((error as? Problem)?.message(language) ?? Problem.target.message(language))
        }
    }

    func cancel() {
        guard isActive else { return }
        end(language("听写已取消。", "Dictation cancelled."))
    }

    private func end(_ message: String?, unavailable: Bool = false) {
        guard isActive else { return }
        session.clear()
        watchdog?.cancel()
        watchdog = nil
        microphone?.stop()
        microphone = nil
        job?.cancel()
        job = nil
        recognizer = nil
        pinned = nil
        inputStarted = false
        state = .idle
        if !permissions {
            isReady = false
            availability = language("需要在系统中允许麦克风和语音识别。", "Allow Microphone and Speech Recognition in macOS.")
        } else if unavailable, let message {
            isReady = false
            availability = message
        }
        if let message { feedback?(message) }
        onEnd?()
    }
}
