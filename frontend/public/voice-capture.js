// Mono PCM from the browser's 16 kHz audio context. No monitoring output.
class VoiceCapture extends AudioWorkletProcessor {
  process(inputs) {
    const samples = inputs[0]?.[0]
    if (samples) this.port.postMessage(samples)
    return true
  }
}
registerProcessor('voice-capture', VoiceCapture)
