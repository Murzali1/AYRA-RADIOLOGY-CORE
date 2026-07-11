import React, { useState, useEffect } from 'react';

/**
 * MAIN TOOLBAR
 *
 * Minimal UI with only four elements:
 * 1. Status indicator (AYRA ready)
 * 2. Microphone button (managed in ToolsPanel/LeftPanel)
 * 3. Tools menu button
 * 4. Sphere (in center)
 */
export default function MainToolbar({ onToolsMenuOpen }) {
  return (
    <div
      style={{
        position: 'fixed',
        top: 0,
        left: 0,
        right: 0,
        height: '64px',
        background: 'rgba(2, 6, 23, 0.95)',
        border: 'none',
        borderBottom: '1px solid rgba(148, 163, 184, 0.1)',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        padding: '0 20px',
        zIndex: 100,
        backdropFilter: 'blur(8px)',
      }}
    >
      {/* LEFT: Status indicator */}
      <div
        style={{
          display: 'flex',
          alignItems: 'center',
          gap: '8px',
          fontSize: '12px',
          color: '#94a3b8',
        }}
      >
        <div
          style={{
            width: '8px',
            height: '8px',
            borderRadius: '50%',
            background: '#10b981',
            boxShadow: '0 0 8px rgba(16, 185, 129, 0.6)',
            animation: 'pulse 2s cubic-bezier(0.4, 0, 0.6, 1) infinite',
          }}
        />
        <span>AYRA готова</span>
        <style>{`
          @keyframes pulse {
            0%, 100% { opacity: 1; }
            50% { opacity: 0.7; }
          }
        `}</style>
      </div>

      {/* CENTER: Empty space for sphere overlay */}
      <div style={{ flex: 1 }} />

      {/* RIGHT: Tools menu */}
      <div
        style={{
          display: 'flex',
          alignItems: 'center',
          gap: '12px',
        }}
      >
        {/* Tools Menu Button */}
        <button
          onClick={onToolsMenuOpen}
          style={{
            background: 'rgba(148, 163, 184, 0.1)',
            border: '2px solid rgba(148, 163, 184, 0.3)',
            borderRadius: '8px',
            padding: '8px 12px',
            cursor: 'pointer',
            color: '#94a3b8',
            fontSize: '18px',
            transition: 'all 0.2s',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            width: '40px',
            height: '40px',
            fontWeight: 'bold',
            hover: {
              background: 'rgba(148, 163, 184, 0.2)',
            },
          }}
          title="Tools menu"
          onMouseEnter={(e) => {
            e.target.style.background = 'rgba(148, 163, 184, 0.2)';
          }}
          onMouseLeave={(e) => {
            e.target.style.background = 'rgba(148, 163, 184, 0.1)';
          }}
        >
          ☰
        </button>
      </div>
    </div>
  );
}
