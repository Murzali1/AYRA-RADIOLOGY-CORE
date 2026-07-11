import React, { useState, useEffect } from 'react';
import '../styles/transcriptDisplay.css';

export default function TranscriptDisplay() {
  const [transcript, setTranscript] = useState('');
  const [parserEntities, setParserEntities] = useState([]);

  useEffect(() => {
    // Listen for transcript updates from MicrophoneButton
    const handleTranscriptUpdate = (event) => {
      if (event.detail && event.detail.transcript !== undefined) {
        setTranscript(event.detail.transcript);
      }
    };

    // Listen for parser results to highlight
    const handleDiagnosticsUpdate = (event) => {
      if (event.detail && event.detail.entities) {
        // Convert entities to readable words
        const entities = event.detail.entities.map(e =>
          e.replace(/_/g, ' ')
            .replace(/\b\w/g, l => l.toLowerCase())
            .trim()
        );
        setParserEntities(entities);
      }
    };

    window.addEventListener('transcriptUpdate', handleTranscriptUpdate);
    window.addEventListener('diagnosticsUpdate', handleDiagnosticsUpdate);

    return () => {
      window.removeEventListener('transcriptUpdate', handleTranscriptUpdate);
      window.removeEventListener('diagnosticsUpdate', handleDiagnosticsUpdate);
    };
  }, []);

  // Highlight matching words
  const renderHighlightedText = () => {
    if (!transcript) return null;

    const words = transcript.split(/(\s+)/);

    return words.map((word, idx) => {
      const cleanWord = word.toLowerCase().replace(/[.,!?;:]/g, '');
      const isMatched = parserEntities.some(entity => {
        const entityWords = entity.split(/\s+/);
        return entityWords.some(ew => ew === cleanWord);
      });

      if (isMatched) {
        return (
          <span key={idx} className="transcript-highlight">
            {word}
          </span>
        );
      }
      return <span key={idx}>{word}</span>;
    });
  };

  if (!transcript) {
    return null; // Don't show if no transcript
  }

  return (
    <div className="transcript-display">
      <div className="transcript-text">
        {renderHighlightedText()}
      </div>
    </div>
  );
}
