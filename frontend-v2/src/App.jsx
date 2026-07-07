import React, { Suspense } from 'react';
import { Canvas } from '@react-three/fiber';
import './styles/global.css';
import LeftPanel from './components/LeftPanel';
import CenterPanel from './components/CenterPanel';
import RightPanel from './components/RightPanel';

export default function App() {
  return (
    <div className="ayra-container">
      {/* LEFT PANEL: Dialogue, Voice, Demo */}
      <LeftPanel />

      {/* CENTER PANEL: Cognitive Core */}
      <CenterPanel />

      {/* RIGHT PANEL: Diagnostics, Guardian, Questions */}
      <RightPanel />
    </div>
  );
}
