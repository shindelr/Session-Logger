import React from 'react'
import ReactDOM from 'react-dom/client'
import { BrowserRouter } from 'react-router'
import App from './App.tsx'
import './index.css'

// Temporary: force dark mode (shadcn + Bootstrap)
document.documentElement.classList.add('dark')
document.documentElement.dataset.bsTheme = 'dark'

const root = ReactDOM.createRoot(document.getElementById('root')!)
root.render(
// ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <BrowserRouter>
      <App />
    </BrowserRouter>
  </React.StrictMode>,
)
