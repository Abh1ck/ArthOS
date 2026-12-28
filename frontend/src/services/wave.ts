// RMS over short windows, scaled for speech. Silence stays at zero.
export function envelope(samples: Float32Array | Int16Array, bins = 16) {
  const step = Math.ceil(samples.length / bins)
  const scale = samples instanceof Int16Array ? 32768 : 1
  return Array.from({length: bins}, (_, i) => {
    const block = samples.subarray(i * step, (i + 1) * step)
    let energy = 0
    for (const sample of block) energy += (sample / scale) ** 2
    return Math.min(1, Math.sqrt(energy / (block.length || 1)) * 4)
  })
}

// Decode a copy so visualization can never gate, reroute or mute playback.
export async function meterPlayback(blob: Blob, player: HTMLAudioElement, signal: AbortSignal,
  render: (bars: number[]) => void) {
  if (typeof OfflineAudioContext === 'undefined') return
  try {
    const buffer = await new OfflineAudioContext(1, 1, 16000).decodeAudioData(await blob.arrayBuffer())
    if (signal.aborted) return
    const samples = buffer.getChannelData(0)
    const timer = window.setInterval(() => {
      if (player.paused || player.ended) return
      const end = Math.round(player.currentTime * buffer.sampleRate)
      render(envelope(samples.subarray(Math.max(0, end - 1600), end)))
    }, 80)
    signal.addEventListener('abort', () => clearInterval(timer), {once: true})
  } catch {
    // Unsupported format: keep native audio and the text status.
  }
}
