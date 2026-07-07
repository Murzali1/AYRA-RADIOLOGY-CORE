import React from 'react';

export default function Header({ status }) {
  return (
    <div className="ayra-section">
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: '12px' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
          <div style={{ fontSize: '32px', color: '#22c55e', filter: 'drop-shadow(0 0 8px #22c55e)' }}>
            ⬢
          </div>
          <div>
            <div style={{ fontSize: '18px', fontWeight: 700, color: '#e0e7ff', letterSpacing: '1px' }}>
              AYRA
            </div>
            <div style={{ fontSize: '10px', color: '#94a3b8', textTransform: 'uppercase', letterSpacing: '0.5px' }}>
              Клинический ассистент
            </div>
          </div>
        </div>
        <div
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: '8px',
            padding: '6px 12px',
            background: 'rgba(34, 197, 94, 0.1)',
            border: '1px solid rgba(34, 197, 94, 0.3)',
            borderRadius: '6px',
            fontSize: '12px',
            color: '#22c55e',
          }}
        >
          <span
            style={{
              display: 'inline-block',
              width: '8px',
              height: '8px',
              background: '#22c55e',
              borderRadius: '50%',
              animation: 'pulse 2s ease-in-out infinite',
            }}
          />
          Готова
        </div>
      </div>
    </div>
  );
}
