// Hands the microphone's samples to the page in blocks, in order and without gaps.
class Tap extends AudioWorkletProcessor {
  constructor() {
    super();
    this.block = new Float32Array(512) /* 11 ms: the sound is streamed on as it comes */;
    this.filled = 0;
  }

  process(inputs) {
    const channel = inputs[0]?.[0];
    if (channel) {
      this.block.set(channel, this.filled);
      this.filled += channel.length;
      if (this.filled >= this.block.length) {
        this.port.postMessage(this.block.slice());
        this.filled = 0;
      }
    }
    return true;
  }
}
registerProcessor("tap", Tap);
