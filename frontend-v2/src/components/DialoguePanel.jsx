import React, { useEffect, useRef } from 'react';

export default function DialoguePanel({ dialogue }) {
  const containerRef = useRef(null);

  useEffect(() => {
    if (containerRef.current) {
      containerRef.current.scrollTop = containerRef.current.scrollHeight;
    }
  }, [dialogue]);

  return (
    <div className="ayra-section" style={{ flex: 1, minHeight: '200px' }}>
      <div className="ayra-section-title">Диалог</div>
      <div
        ref={containerRef}
        style={{
          flex: 1,
          display: 'flex',
          flexDirection: 'column',
          gap: '12px',
          overflowY: 'auto',
          paddingRight: '8px',
        }}
      >
        {dialogue.map((item) => (
          <div
            key={item.id}
            style={{
              padding: '12px',
              background: item.speaker === 'AYRA' ? 'rgba(16, 185, 129, 0.1)' : 'rgba(59, 130, 246, 0.1)',
              borderLeft: `3px solid ${item.speaker === 'AYRA' ? '#10b981' : '#3b82f6'}`,
              borderRadius: '6px',
              fontSize: '13px',
              animation: 'slideInUp 0.3s ease-out',
            }}
          >
            <div style={{ fontSize: '11px', fontWeight: 600, color: '#cbd5e1', textTransform: 'uppercase', marginBottom: '4px' }}>
              {item.speaker}
            </div>
            <div style={{ color: '#e0e7ff' }}>{item.text}</div>
            <div style={{ fontSize: '10px', color: '#64748b', marginTop: '6px' }}>
              {item.timestamp}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
