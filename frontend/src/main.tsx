import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './index.css'
import App from './App.tsx'
import './fx/fx.css'
import './fx/premium.css'
import './fx/motion.css'
import './fx/thinking.css'
import { startSpotlight } from './fx/spotlight'

startSpotlight()

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <App />
  </StrictMode>,
)
