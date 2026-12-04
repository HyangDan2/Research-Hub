import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import { HashRouter } from 'react-router-dom';
import App from './App';
import { DataProvider } from './app/DataProvider';

import 'katex/dist/katex.min.css';
import './styles/tokens.css';
import './styles/shell.css';
import './styles/components.css';
import './styles/workspaces.css';

const host = document.getElementById('root');
if (!host) throw new Error('Root element #root is missing');

createRoot(host).render(
  <StrictMode>
    <HashRouter>
      <DataProvider>
        <App />
      </DataProvider>
    </HashRouter>
  </StrictMode>,
);
