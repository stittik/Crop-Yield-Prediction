import { NativeModules, NativeEventEmitter, Platform } from 'react-native';

const { VideoAgent } = NativeModules;

const VideoAgentEmitter = new NativeEventEmitter(VideoAgent);

class VideoAgentSDK {
  constructor() {
    this.listeners = [];
  }

  async initializeVideoCall(roomUrl, token) {
    try {
      const result = await VideoAgent.initializeVideoCall(roomUrl, token);
      return result;
    } catch (error) {
      throw new Error(`Failed to initialize video call: ${error.message}`);
    }
  }

  async startRecording() {
    try {
      const result = await VideoAgent.startRecording();
      return result;
    } catch (error) {
      throw new Error(`Failed to start recording: ${error.message}`);
    }
  }

  async stopRecording() {
    try {
      const result = await VideoAgent.stopRecording();
      return result;
    } catch (error) {
      throw new Error(`Failed to stop recording: ${error.message}`);
    }
  }

  async leaveCall() {
    try {
      const result = await VideoAgent.leaveCall();
      return result;
    } catch (error) {
      throw new Error(`Failed to leave call: ${error.message}`);
    }
  }

  addEventListener(event, callback) {
    const listener = VideoAgentEmitter.addListener(event, callback);
    this.listeners.push(listener);
    return listener;
  }

  removeEventListener(listener) {
    listener.remove();
    this.listeners = this.listeners.filter(l => l !== listener);
  }

  removeAllListeners() {
    this.listeners.forEach(listener => listener.remove());
    this.listeners = [];
  }
}

export default new VideoAgentSDK();