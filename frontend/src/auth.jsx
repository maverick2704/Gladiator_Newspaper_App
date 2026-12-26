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
  const navigate = useNavigate()
  const api = useCallback(async (path, options = {}) => {
    const response = await fetch('/api' + path, {...options, credentials:'include'})
    if (!response.ok) {
      if (response.status === 401 && path !== '/auth/login') {
        setUser(null)
        navigate('/login', {replace:true})
      }
      if (response.status === 403) navigate('/403', {replace:true})
      throw new Error(response.status === 400 ? 'Unknown team. Return to your default edition.' :
        'This request could not be completed. Please try again.')
    }
    if (response.status === 204) return
    return path.startsWith('/export') ? response.blob() : response.json()
  }, [navigate])
  useEffect(() => {
    if (user !== undefined) return
    const request = new AbortController()
    api('/auth/me', {signal:request.signal}).then(setUser).catch(() => {
      if (!request.signal.aborted) setUser(null)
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
    {user === undefined ? <p className="loading">Opening the newspaper…</p> : children}
  </AuthContext.Provider>
}

export function ProtectedRoute({allowedRoles, children}) {
  const {user} = useAuth()
  if (!user) return <Navigate replace to="/login"/>
  return allowedRoles.includes(user.role) ? children : <Navigate replace to="/403"/>
}
