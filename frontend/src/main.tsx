import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './launcher/launcher.css'
import Launcher from './launcher/Launcher'
import Inside from './views/Inside'
import SetupGate from './views/Setup'

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <SetupGate>
      {location.hash === '#inside' ? <Inside /> : <Launcher />}
    </SetupGate>
  </StrictMode>,
)
