// Everything the mic meter remembers from one buffer to the next.

import { emptyCapture } from "./rawCapture";

export function createMicSession(status) {
  return {
    status,
    lastScreenUpdateMs: 0,
    bufferCount: 0,
    samples: [], // the last second of decimated audio
    // Running count of analysed samples. A new id means phases are not comparable.
    clock: { id: null, source: null, total: 0, offset: 0 },
    lowFrequency: { history: [], lastUpdateMs: 0 },
    targetTone: { history: [], lastUpdateMs: 0 },
    toneBank: { lastUpdateMs: 0 },
    rawCapture: emptyCapture(),
  };
}
