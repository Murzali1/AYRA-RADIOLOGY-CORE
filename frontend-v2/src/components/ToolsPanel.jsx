import React from 'react';

/**
 * TOOLS PANEL
 *
 * Side panel that opens when ☰ Tools button is clicked.
 * Contains all hidden UI elements.
 */
export default function ToolsPanel({ isOpen, onClose, children }) {
  if (!isOpen) return null;

  return (
    <>
      {/* Backdrop */}
      <div
        onClick={onClose}
        style={{
          position: 'fixed',
          top: 0,
          left: 0,
          right: 0,
          bottom: 0,
          background: 'rgba(0, 0, 0, 0.5)',
          zIndex: 200,
          backdropFilter: 'blur(4px)',
        }}
      />

      {/* Side panel */}
      <div
        style={{
          position: 'fixed',
          top: 0,
          right: 0,
          width: '100%',
          maxWidth: '500px',
          height: '100vh',
          background: 'rgba(2, 6, 23, 0.98)',
          border: '1px solid rgba(148, 163, 184, 0.2)',
          borderLeft: '2px solid rgba(6, 212, 255, 0.3)',
          zIndex: 201,
          overflowY: 'auto',
          boxShadow: '-4px 0 20px rgba(0, 0, 0, 0.5)',
          animation: 'slideIn 0.3s ease-out',
        }}
      >
        <style>{`
          @keyframes slideIn {
            from {
              transform: translateX(100%);
              opacity: 0;
            }
            to {
              transform: translateX(0);
              opacity: 1;
            }
          }
        `}</style>

        {/* Header */}
        <div
          style={{
            padding: '16px',
            borderBottom: '1px solid rgba(148, 163, 184, 0.1)',
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
          }}
        >
          <h3 style={{ margin: 0, color: '#e2e8f0', fontSize: '16px', fontWeight: 600 }}>
            Инструменты
          </h3>
          <button
            onClick={onClose}
            style={{
              background: 'none',
              border: 'none',
              color: '#94a3b8',
              cursor: 'pointer',
              fontSize: '20px',
              padding: '4px',
            }}
          >
            ✕
          </button>
        </div>

        {/* Content */}
        <div className="tools-panel-content" style={{ padding: '16px' }}>
          {children}
        </div>
      </div>
    </>
  );
}
