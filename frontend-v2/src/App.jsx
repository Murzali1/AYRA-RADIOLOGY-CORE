import React, { Suspense } from 'react';
import './styles/global.css';
import CenterPanel from './components/CenterPanel';

export default function App() {
  return (
    <div className="ayra-container">
      <CenterPanel />
    </div>
  );
}
