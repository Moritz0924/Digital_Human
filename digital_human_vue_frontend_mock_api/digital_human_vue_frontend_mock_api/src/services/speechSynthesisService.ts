export function speakText(text: string, onEnd?: () => void): void {
  if (!('speechSynthesis' in window)) {
    globalThis.setTimeout(() => onEnd?.(), 1600)
    return
  }

  window.speechSynthesis.cancel()
  const utterance = new SpeechSynthesisUtterance(text)
  utterance.lang = 'zh-CN'
  utterance.rate = 0.95
  utterance.pitch = 1
  utterance.volume = 1
  utterance.onend = () => onEnd?.()
  utterance.onerror = () => onEnd?.()
  window.speechSynthesis.speak(utterance)
}

export function stopSpeak(): void {
  if ('speechSynthesis' in window) window.speechSynthesis.cancel()
}
