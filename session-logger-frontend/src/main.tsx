import React from 'react'
import ReactDOM from 'react-dom/client'
import { BrowserRouter } from 'react-router'
import App from './App.tsx'
import { RequireAuth } from './lib/require-auth'
import './index.css'

// Temporary: force dark mode
document.documentElement.classList.add('dark')

const root = ReactDOM.createRoot(document.getElementById('root')!)
root.render(
// ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <BrowserRouter>
      <RequireAuth>
        <App />
      </RequireAuth>
    </BrowserRouter>
  </React.StrictMode>,
)
