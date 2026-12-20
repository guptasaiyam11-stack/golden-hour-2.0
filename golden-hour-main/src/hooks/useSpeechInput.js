import { useRef, useState } from 'react';

export function useSpeechInput({ lang = 'en-IN', onTranscript } = {}) {
  const SpeechRecognition =
    typeof window !== 'undefined' && (window.SpeechRecognition || window.webkitSpeechRecognition);
  const supported = Boolean(SpeechRecognition);
  const [listening, setListening] = useState(false);
  const [speechError, setSpeechError] = useState('');
  const recognitionRef = useRef(null);

  const start = () => {
    if (!supported) {
      setSpeechError('Browser Speech Recognition is not supported on this device. Please type manually.');
      return;
    }
    setSpeechError('');
    const rec = new SpeechRecognition();
    rec.lang = lang;
    rec.interimResults = false;
    rec.maxAlternatives = 1;
    rec.onstart = () => setListening(true);
    rec.onend = () => setListening(false);
    rec.onerror = (e) => { setListening(false); setSpeechError(`Voice input error: ${e.error}`); };
    rec.onresult = (e) => {
      const transcript = e.results?.[0]?.[0]?.transcript || '';
      if (transcript && onTranscript) onTranscript(transcript);
    };
    recognitionRef.current = rec;
    rec.start();
  };

  const stop = () => { recognitionRef.current?.stop(); setListening(false); };
  return { supported, listening, speechError, start, stop };
}
