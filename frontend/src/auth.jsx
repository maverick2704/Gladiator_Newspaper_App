import React, {createContext, useCallback, useContext, useEffect, useState} from 'react'
import {Navigate, useNavigate} from 'react-router-dom'

export const roles = {
  devops: 'DevOps', cxo: 'CXO', scrum_master: 'Scrum Master',
  product_manager: 'Product Manager', agile_team: 'Agile Team'
}
export const home = user => user ? '/newspaper/' + user.role.replaceAll('_', '-') : '/login'
const AuthContext = createContext(null)
export const useAuth = () => useContext(AuthContext)

export function AuthProvider({children}) {
  const [user, setUser] = useState(undefined)
  const [unavailable, setUnavailable] = useState(false)
  const navigate = useNavigate()
  const api = useCallback(async (path, options = {}) => {
    let response
    try {
      response = await fetch('/api' + path, {...options, credentials:'include'})
    } catch (error) {
      if (error.name === 'AbortError') throw error
      throw new Error('The newspaper service is unavailable. Check your connection and try again.')
    }
    if (!response.ok) {
      if (response.status === 401 && path !== '/auth/login') {
        if (path === '/auth/me') return null
        setUser(null)
        navigate('/login', {replace:true})
      }
      if (response.status === 403) navigate('/403', {replace:true})
      if ((response.status === 400 || response.status === 422) && (path.startsWith("/newspaper/me") || path.startsWith("/teams"))) {
        const body = await response.json().catch(()=>({}))
        throw new Error(body.detail === 'Unknown team_key' ? 'Unknown team. Return to your default edition.' :
          'Choose a valid edition date between years 0002 and 9998.')
      }
      throw new Error('This request could not be completed. Please try again.')
    }
    if (response.status === 204) return
    return path.startsWith('/export') ? response.blob() : response.json()
  }, [navigate])
  useEffect(() => {
    if (user !== undefined) return
    const request = new AbortController()
    api('/auth/me', {signal:request.signal}).then(setUser).catch(() => {
      if (!request.signal.aborted) setUnavailable(true)
    })
    return () => request.abort()
  }, [api, user])

  async function login(username, password) {
    const account = await api('/auth/login', {
      method:'POST', headers:{'Content-Type':'application/json'},
      body:JSON.stringify({username, password})
    })
    setUser(account)
    navigate(home(account), {replace:true})
  }
  async function logout() {
    await api('/auth/logout', {method:'POST'})
    setUser(null)
    navigate('/login', {replace:true})
  }

  return <AuthContext.Provider value={{user, login, logout, api}}>
    {user !== undefined ? children : unavailable ?
      <main className="loading">
        <h1>Prodify Newspaper</h1>
        <p role="alert">The newspaper service is unavailable. Check your connection and try again.</p>
        <button className="primary" onClick={()=>window.location.reload()}>Try again</button>
      </main> : <p className="loading" role="status">Opening the newspaper…</p>}
  </AuthContext.Provider>
}

export function ProtectedRoute({allowedRoles, children}) {
  const {user} = useAuth()
  if (!user) return <Navigate replace to="/login"/>
  return allowedRoles.includes(user.role) ? children : <Navigate replace to="/403"/>
}
