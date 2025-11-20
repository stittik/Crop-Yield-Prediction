import Foundation
import Daily
import React

@objc(VideoAgentModule)
class VideoAgentModule: NSObject, RCTBridgeModule, CallClientDelegate {
    static func moduleName() -> String! {
        return "VideoAgent"
    }

    private var callClient: CallClient?

    override init() {
        super.init()
        self.callClient = CallClient()
        self.callClient?.delegate = self
    }

    @objc
    func initializeVideoCall(_ roomUrl: String, token: String, resolver resolve: @escaping RCTPromiseResolveBlock, rejecter reject: @escaping RCTPromiseRejectBlock) {
        do {
            let callOptions = CallOptions(url: URL(string: roomUrl)!, token: token)
            try callClient?.join(options: callOptions)

            let result: [String: Any] = ["status": "joined"]
            resolve(result)
        } catch {
            reject("INIT_ERROR", error.localizedDescription, error)
        }
    }

    @objc
    func startRecording(_ resolve: @escaping RCTPromiseResolveBlock, rejecter reject: @escaping RCTPromiseRejectBlock) {
        do {
            try callClient?.startRecording()
            resolve("Recording started")
        } catch {
            reject("RECORD_ERROR", error.localizedDescription, error)
        }
    }

    @objc
    func stopRecording(_ resolve: @escaping RCTPromiseResolveBlock, rejecter reject: @escaping RCTPromiseRejectBlock) {
        do {
            try callClient?.stopRecording()
            resolve("Recording stopped")
        } catch {
            reject("RECORD_ERROR", error.localizedDescription, error)
        }
    }

    @objc
    func leaveCall(_ resolve: @escaping RCTPromiseResolveBlock, rejecter reject: @escaping RCTPromiseRejectBlock) {
        do {
            try callClient?.leave()
            resolve("Left call")
        } catch {
            reject("LEAVE_ERROR", error.localizedDescription, error)
        }
    }

    // CallClientDelegate methods
    func callClient(_ callClient: CallClient, participantJoined participant: Participant) {
        print("Participant joined: \(participant.id)")
        // Emit event to React Native
        sendEvent(withName: "onParticipantJoined", body: participant.id)
    }

    func callClient(_ callClient: CallClient, participantLeft participant: Participant) {
        print("Participant left: \(participant.id)")
        sendEvent(withName: "onParticipantLeft", body: participant.id)
    }

    func callClient(_ callClient: CallClient, error: Error) {
        print("Call error: \(error.localizedDescription)")
        sendEvent(withName: "onCallError", body: error.localizedDescription)
    }

    // RCTEventEmitter
    override func supportedEvents() -> [String]! {
        return ["onParticipantJoined", "onParticipantLeft", "onCallError"]
    }
}