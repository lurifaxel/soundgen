// Hands the microphone's samples to the page in blocks, in order and without gaps.
class Tap extends AudioWorkletProcessor {
  constructor() {
    super();
    this.block = new Float32Array(512) /* 11 ms: the sound is streamed on as it comes */;
    this.filled = 0;
    this.heard = false;
  }

  process(inputs) {
    const channel = inputs[0]?.[0];
    this.heard ||= Boolean(channel);
    // Once the microphone has delivered, a turn without it is filled with silence: the sample count is the clock,
    // and the page marks silence this exact as damage.
    if (this.heard) {
      if (channel) this.block.set(channel, this.filled);
      else this.block.fill(0, this.filled, this.filled + 128);
      this.filled += channel?.length ?? 128;
      if (this.filled >= this.block.length) {
        this.port.postMessage(this.block.slice());
        this.filled = 0;
      }
    }
    return true;
  }
}
registerProcessor("tap", Tap);
